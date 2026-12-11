# -*- coding: utf-8 -*-
"""harness_backend.py — 可插拔工具后端 (2026-12-11, D 指令: 模块化/接口/解耦/可迁移).

三条 Protocol (LLM/Search/CodeExec) + 默认 Local 实现 + CC/DSH 宿主桩。
状态机通过 HarnessBackend 调用工具, 不直接 import ablation_harness/research_hook。

接口冻结: LocalLLMBackend.call 签名与 ablation_harness.call_llm 完全一致。
可迁移: 换 backend = 换宿主 (cc/DSH/独立进程), 状态机代码不动。
"""
from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional
import subprocess, tempfile, os, shutil, time


# ═══════════════════════════════════════════════════════════════
#  LLM Backend
# ═══════════════════════════════════════════════════════════════

class LLMBackend(ABC):
    """LLM 调用抽象。签名与 ablation_harness.call_llm 对齐。"""

    @abstractmethod
    def call(
        self,
        prompt: str,
        max_tokens: int = 8000,
        temperature: float = 0.7,
        top_p: float = 0.95,
        retries: int = 3,
        timeout: int = 600,
        enable_thinking: bool = False,
        seed: Optional[int] = None,
    ) -> tuple[str, dict]:
        """返回 (text, usage_dict)。"""
        ...

    @property
    def name(self) -> str:
        return self.__class__.__name__


class LocalLLMBackend(LLMBackend):
    """默认后端: 委托 ablation_harness.call_llm (8787 vLLM, 零行为变化)。"""

    def call(self, prompt, max_tokens=8000, temperature=0.7, top_p=0.95,
             retries=3, timeout=600, enable_thinking=False, seed=None):
        from ablation_harness import call_llm
        return call_llm(prompt, max_tokens=max_tokens, temperature=temperature,
                        top_p=top_p, retries=retries, timeout=timeout,
                        enable_thinking=enable_thinking, seed=seed)

    @property
    def name(self) -> str:
        return "Local(8787)"


class CCBackend(LLMBackend):
    """Claude Code 后端: 通过 cc --print 子进程调用。
    模型由 cc settings.json 决定 (当前: Qwen4-35B-A3B via oMLX 8000)。
    """

    def __init__(self, cc_bin: str = "claude", workdir: str = "."):
        self.cc_bin = cc_bin
        self.workdir = workdir

    def call(self, prompt, max_tokens=8000, temperature=0.7, top_p=0.95,
             retries=3, timeout=600, enable_thinking=False, seed=None):
        # cc --print 是单轮无状态调用
        cmd = [self.cc_bin, "--print", "--max-turns", "1", prompt]
        try:
            p = subprocess.run(cmd, capture_output=True, text=True,
                               timeout=timeout, cwd=self.workdir)
            text = p.stdout.strip()
            if p.returncode != 0:
                raise RuntimeError(f"cc exit {p.returncode}: {p.stderr[:500]}")
            return text, {"source": "cc", "exit": p.returncode}
        except FileNotFoundError:
            raise RuntimeError(f"cc binary not found: {self.cc_bin}")
        except subprocess.TimeoutExpired:
            raise RuntimeError(f"cc timeout ({timeout}s)")

    @property
    def name(self) -> str:
        return f"CC({self.cc_bin})"


class DSHBackend(LLMBackend):
    """DSH Desktop 后端: 通过 dsh-send CLI 调用。
    模型由 DSH profile 决定 (当前 desktop: qwen3.8-27b via vLLM 8787)。
    """

    def __init__(self, dsh_send: str = "~/.local/bin/dsh-send",
                 profile: str = "desktop"):
        self.dsh_send = os.path.expanduser(dsh_send)
        self.profile = profile

    def call(self, prompt, max_tokens=8000, temperature=0.7, top_p=0.95,
             retries=3, timeout=600, enable_thinking=False, seed=None):
        cmd = [self.dsh_send, "--profile", self.profile, prompt]
        try:
            p = subprocess.run(cmd, capture_output=True, text=True,
                               timeout=timeout)
            text = p.stdout.strip()
            if p.returncode != 0:
                raise RuntimeError(f"dsh-send exit {p.returncode}: {p.stderr[:500]}")
            return text, {"source": "dsh", "exit": p.returncode}
        except FileNotFoundError:
            raise RuntimeError(f"dsh-send not found: {self.dsh_send}")
        except subprocess.TimeoutExpired:
            raise RuntimeError(f"dsh-send timeout ({timeout}s)")

    @property
    def name(self) -> str:
        return f"DSH({self.profile})"


# ═══════════════════════════════════════════════════════════════
#  Search Backend
# ═══════════════════════════════════════════════════════════════

@dataclass
class Source:
    title: str
    url: str
    snippet: str = ""
    source_type: str = "web"  # web/arxiv/wiki/local_kb


class SearchBackend(ABC):
    """检索抽象。"""

    @abstractmethod
    def search(self, qid: str, query: str, max_results: int = 5) -> list[Source]:
        ...

    @property
    def name(self) -> str:
        return self.__class__.__name__


class LocalSearchBackend(SearchBackend):
    """默认后端: 委托 research_hook (ego-browser + Wikipedia + arXiv)。"""

    def search(self, qid, query, max_results=5):
        from research_hook import research_hook
        raw = research_hook(qid, query, max_results=max_results)
        # research_hook 返回 list[dict] 或 list[str]
        results = []
        for item in (raw or []):
            if isinstance(item, dict):
                results.append(Source(
                    title=item.get("title", ""),
                    url=item.get("url", ""),
                    snippet=item.get("snippet", item.get("text", ""))[:300],
                    source_type=item.get("type", "web"),
                ))
            elif isinstance(item, str):
                results.append(Source(title=query, url="", snippet=item[:300]))
        return results

    @property
    def name(self) -> str:
        return "Local(research_hook)"


class HostSearchBackend(SearchBackend):
    """宿主检索: 委托给 cc/DSH 的内置 web 工具。
    实现方式: 写一个临时 prompt 让宿主执行搜索, 解析输出。
    (当前为桩, 待宿主 API 稳定后填充)
    """

    def __init__(self, llm: LLMBackend):
        self._llm = llm

    def search(self, qid, query, max_results=5):
        prompt = (
            f"搜索以下主题并返回 {max_results} 个最相关的来源 (标题+URL+摘要):\n"
            f"{query}\n\n"
            f"格式 (每行一条, JSON):\n"
            f'[{{"title":"...","url":"...","snippet":"..."}}]'
        )
        text, _ = self._llm.call(prompt, max_tokens=2048, temperature=0.0)
        import json, re
        m = re.search(r"\[.*\]", text, re.S)
        if not m:
            return []
        try:
            items = json.loads(m.group())
            return [Source(title=i.get("title", ""), url=i.get("url", ""),
                           snippet=i.get("snippet", "")[:300]) for i in items]
        except (json.JSONDecodeError, TypeError):
            return []

    @property
    def name(self) -> str:
        return f"Host(via {self._llm.name})"


# ═══════════════════════════════════════════════════════════════
#  Code Exec Backend
# ═══════════════════════════════════════════════════════════════

class CodeExecBackend(ABC):
    """代码执行抽象。"""

    @abstractmethod
    def execute(self, code: str, timeout: int = 30) -> str:
        """执行 python 代码, 返回 stdout(+stderr)。"""
        ...

    @property
    def name(self) -> str:
        return self.__class__.__name__


class LocalCodeExecBackend(CodeExecBackend):
    """默认后端: subprocess python3 (与 synthesis._exec_code_block 一致)。"""

    def execute(self, code: str, timeout: int = 30) -> str:
        code = code.strip()
        lines = code.split("\n")
        if lines and lines[0].strip().lower() in ("python", "python3", "```python", "```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        code = "\n".join(lines).strip()
        if not code:
            return "[代码执行] 空代码块"
        fd, path = tempfile.mkstemp(suffix=".py", dir="/tmp")
        try:
            with open(path, "w") as f:
                f.write(code)
            p = subprocess.run(["python3", path], capture_output=True, text=True,
                               timeout=timeout, cwd="/tmp")
            out = (p.stdout or "") + (("\n[stderr]\n" + p.stderr) if p.stderr else "")
            if len(out) > 3000:
                out = out[:1500] + "\n...[截断]...\n" + out[-1500:]
            return f"[代码执行] exit={p.returncode}\n{out.strip() or '(无输出)'}"
        except subprocess.TimeoutExpired:
            return f"[代码执行] 超时({timeout}s)"
        except Exception as e:
            return f"[代码执行] 错误: {e}"
        finally:
            try:
                os.unlink(path)
            except OSError:
                pass

    @property
    def name(self) -> str:
        return "Local(python3)"


class HostCodeExecBackend(CodeExecBackend):
    """宿主代码执行: 委托给 cc/DSH 的 Bash 工具。"""

    def __init__(self, llm: LLMBackend):
        self._llm = llm

    def execute(self, code: str, timeout: int = 30) -> str:
        prompt = (
            f"执行以下 Python 代码并返回完整 stdout 和 stderr:\n"
            f"```python\n{code}\n```\n"
            f"只返回执行结果, 不要解释。"
        )
        text, _ = self._llm.call(prompt, max_tokens=4096, temperature=0.0)
        return f"[代码执行] (via {self._llm.name})\n{text}"

    @property
    def name(self) -> str:
        return f"Host(via {self._llm.name})"


# ═══════════════════════════════════════════════════════════════
#  Composite: HarnessBackend
# ═══════════════════════════════════════════════════════════════

@dataclass
class HarnessBackend:
    """组合后端: 状态机通过这一个对象访问所有工具。
    
    可迁移: 换 HarnessBackend 实例 = 换宿主, 状态机代码不动。
    解耦: 状态机不直接 import ablation_harness/research_hook/subprocess。
    """
    llm: LLMBackend = field(default_factory=LocalLLMBackend)
    search: SearchBackend = field(default_factory=LocalSearchBackend)
    code_exec: CodeExecBackend = field(default_factory=LocalCodeExecBackend)

    @classmethod
    def local(cls) -> "HarnessBackend":
        """默认: 全部 Local (与改动前行为一致)。"""
        return cls(llm=LocalLLMBackend(),
                   search=LocalSearchBackend(),
                   code_exec=LocalCodeExecBackend())

    @classmethod
    def cc(cls, cc_bin: str = "claude", workdir: str = ".") -> "HarnessBackend":
        """Claude Code 宿主。"""
        llm = CCBackend(cc_bin=cc_bin, workdir=workdir)
        return cls(llm=llm, search=HostSearchBackend(llm),
                   code_exec=HostCodeExecBackend(llm))

    @classmethod
    def dsh(cls, profile: str = "desktop") -> "HarnessBackend":
        """DSH Desktop 宿主。"""
        llm = DSHBackend(profile=profile)
        return cls(llm=llm, search=HostSearchBackend(llm),
                   code_exec=HostCodeExecBackend(llm))

    def describe(self) -> str:
        return (f"HarnessBackend[llm={self.llm.name}, "
                f"search={self.search.name}, "
                f"code_exec={self.code_exec.name}]")


# ═══════════════════════════════════════════════════════════════
#  模块级便捷函数 (向后兼容: 不改 20+ 个 call 点的 import)
# ═══════════════════════════════════════════════════════════════

_default_backend: HarnessBackend = HarnessBackend.local()


def set_backend(backend: HarnessBackend):
    """切换全局后端 (测试/宿主切换用)。"""
    global _default_backend
    _default_backend = backend


def get_backend() -> HarnessBackend:
    return _default_backend


def call_llm(prompt, max_tokens=8000, temperature=0.7, top_p=0.95,
             retries=3, timeout=600, enable_thinking=False, seed=None):
    """统一 LLM 入口。默认 Local。签名与 ablation_harness.call_llm 一致。"""
    return _default_backend.llm.call(
        prompt, max_tokens=max_tokens, temperature=temperature,
        top_p=top_p, retries=retries, timeout=timeout,
        enable_thinking=enable_thinking, seed=seed)


def search(qid: str, query: str, max_results: int = 5) -> list[Source]:
    """统一检索入口。"""
    return _default_backend.search.search(qid, query, max_results=max_results)


def exec_code(code: str, timeout: int = 30) -> str:
    """统一代码执行入口。"""
    return _default_backend.code_exec.execute(code, timeout=timeout)
