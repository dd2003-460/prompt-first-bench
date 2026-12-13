#!/usr/bin/env python3
"""Trace the canonical node IDs, without turning a gold-tree assertion into empirical proof."""
import json, hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
TREE=ROOT/'bench/gold/tree.json'
OUT=Path(__file__).with_name('gold-56-provenance.md')
# Each entry: what is established by definition/structure; what remains to be established.
D={
'N-0':('成本/通过数与各因子之乘除恒等','重试依赖、不同尝试成本须实测'),
'N-1':('账本把资本与运营分开','货币单位、折现、边界与故障停机重复计数'),
'N-1.1':('资本购买、残值和故障的会计分解','维修、更换与残值是否重叠'),
'N-1.1.1':('卡价+主机形成初始资本','电源散热网络及安装有无遗漏'),
'N-1.1.1.1':('卡价共享为资本和损坏的输入','实际卡型、币种、可用价格和报废价值'),
'N-1.1.1.2':('主机成本单列','对应平台机箱/PSU/CPU/内存/冷却报价'),
'N-1.1.2':('价值路径区分残值、故障、价格波动和持有期','均值和风险/折现不可混算'),
'N-1.1.2.1':('残值与资本减项同币种','二手市场实际可变现价格'),
'N-1.1.2.2':('指定危险率时可由生存函数算失败概率','寿命分布、因果、维修重置及工况标定'),
'N-1.1.2.3':('价格波动独立于故障物理','市场走势及其与残值相关性'),
'N-1.1.2.4':('按持有期将总成本归一化','真实日历寿命及融资成本'),
'N-1.2':('运行电费=整机功率×电价','电价时段、冷却和辅助负载'),
'N-1.2.1':('功率是系统墙上测值而非单卡TDP','设备负载、PSU效率和稳定温度'),
'N-1.2.2':('电价具货币/kWh量纲','地点、税费、峰谷及需量费'),
'N-2':('需求占空比与调度效率可定义为乘积分解','不得和λ测量或故障损失重复'),
'N-2.1':('需求队列空闲会减少利用率','真实trace下稳定负载比例'),
'N-2.2':('调度损耗可独立测量','实际批次/抢占/空转开销'),
'N-3':('任务吞吐可由调度周期换算','连续批次不同长度时必须重新定义t_task与n'),
'N-3.1':('同口径FLOP除以有效算力为时间估算','attention、内存、通信及kernel效率'),
'N-3.1.1':('算量依具体网络与未命中token','模型参数、Q/KV维度、causal mask'),
'N-3.1.2':('算力峰值依卡型、精度、稀疏性','使用相应硬件手册并匹配kernel'),
'N-3.1.3':('MFU是测得有效算力/可比峰值','设备/阶段/batch共同变化'),
'N-3.1.4':('投影与FFN属于矩阵乘族','激活dtype和形状对应的实际kernel'),
'N-3.1.4.1':('算术强度与ridge决定理想roofline','GEMM实际批次大小和数据移动'),
'N-3.1.4.2':('launch/尾块/量化可引入损失','不能预设高MFU，应测算子占比'),
'N-3.1.5':('softmax/norm/写KV形成非GEMM工作','融合后不同内存层通信和算力'),
'N-3.1.5.1':('低强度操作可能受带宽限制','AI≈1不是对全部融合kernel普遍成立'),
'N-3.1.5.2':('roofline给理论上界','η和时间占比测量，不可假设极低'),
'N-3.1.6':('算子融合可减少中间HBM流量','融合开销与端到端收益需实测'),
'N-3.2':('未共享KV和权重的简单带宽时间模型','实际并发共享、通信、非带宽瓶颈'),
'N-3.2.1':('权重字节依参数、精度、元数据','模型文件、量化scale和复制成本'),
'N-3.2.2':('full attention缓存容量随KV头与长度增长','不同层、缓存精度、共享前缀'),
'N-3.2.3':('峰值带宽可查厂商规格','具体SKU与实效带宽'),
'N-3.2.4':('有效带宽/峰值定义','随batch、跨卡互联、温度测量'),
'N-3.2.5':('权重读取可近似顺序流','近峰值不是保证，应测kernel与分片'),
'N-3.2.6':('paged KV可能gather访问','实际布局、重用与访存统计'),
'N-3.2.6.1':('碎片与粒度失配会造成无效流量','需确认实现、对齐和具体读取量'),
'N-3.2.6.2':('有效gather折扣可作为实验参数','不是跨模型通用常数'),
'N-3.2.7':('工作集超L2时缓存收益可能降低','局部复用、共享prefix与kernel调度反例'),
'N-3.2.8':('batch很小时矩阵较瘦','M=1不保证固定库路由或禁用Tensor Core'),
'N-3.2.8.1':('具体库可能选择向量核','原树绝对路由断言不具普适性，须profile'),
'N-3.2.8.2':('低算术强度会受roofline限制','L2驻留和量化均改变AI'),
'N-3.2.8.3':('roofline可给理想算力上界','原树util等式非严格恒等，需校准'),
'N-3.2.9':('批次增加使权重分摊与KV压力并存','非同步请求与跨卡通信'),
'N-3.2.9.1':('较大矩阵可能提升硬件利用','具体kernel、token数和瓶颈测量'),
'N-3.2.9.2':('独立KV一般按并发增长','共享prefix/cascade及内存量化例外'),
'N-3.2.9.3':('最优整数batch是约束优化问题','真实吞吐、TP和单流SLO联合测量'),
'N-4':('成功数/尝试数进入任务成本','质量测评、重试相关性、量化差异'),
'N-5':('筛选可行后再比较成本','候选集合与可用性完整度'),
'N-5.1':('显存容量约束限定并发','精确可用显存、共享、碎片和工作区'),
'N-5.2':('20tok/s给必要资源约束','带宽阈值依batch、缓存、计算与互联'),
'N-5.3':('前缀复用可减少重复prefill','命中率定义、分布、驱逐和多租户隔离'),
'N-1.1.2.2.1':('随机故障hazard可作为模型分量','实际设备基线和工况相关性；原数值不可沿用'),
'N-1.1.2.2.2':('热循环和电迁移是候选损伤机制','不同通道阈值与hazard映射及相关性待标定'),
'N-1.1.2.2.3':('模型中的D_crit可代表失效阈值','没有对应目标卡材质的实测阈值'),
'N-5.4':('热降频会影响有效吞吐','真实芯片温度、热阻和风道负载测试'),
}

def main():
 raw=TREE.read_bytes(); tree=json.loads(raw); nodes=tree['nodes']; ids=[n['id'] for n in nodes]
 assert len(nodes)==tree['node_count']==56 and len(set(ids))==56 and set(ids)==set(D)
 out=['# Canonical gold：56 节点逐一来源与证据边界','','原件 `bench/gold/tree.json`，SHA-256 `'+hashlib.sha256(raw).hexdigest()+'`。逐节点**结构/文本来源为②本地原件**；不把 gold 叙述、旧数值或分数自动升级为①实测。关联文献与类型见下；无公式的节点按 label/note 原义记录。WorkBuddy 方法论源 `bench/gold/tco-curve-expansion-20261209.md`，其数值已 INVALID。节点声明 56/56 ≠ 每个物理与经济 claim 已独立证实。','','- ① 一手支持：Kwon/PagedAttention https://arxiv.org/abs/2309.06180 、Dao/FlashAttention https://arxiv.org/abs/2205.14135 、NASA 可靠性指南 https://nepp.nasa.gov/docuploads/77082CF9-CD35-4B5F-9CAE5004DE386E64/Guidelines%20for%20using%20PEMs.pdf ；其结论适用范围不自动外推到该硬件。','- ③ 待核验：价格、功耗、η、热寿命、任务质量及原件历史 SHARE/数值仅为假设或旧语境，未作为事实复用。','','| ID / 原名 | provenance（等级/推导链） | 已确定部分 | 剩余/未验证 |','|---|---|---|---|']
 for n in nodes:
  i=n['id']; label=n.get('label') or n.get('note','').split(';')[0] or n.get('formula','') or '空标签'
  parent=n.get('parent') or '根'; f=n.get('formula') or '无公式'; f=f.replace('|','/').replace('\n',' ')
  known,gap=D[i]
  evidence='② tree.json:'+i+' → 父 '+parent+'；`'+f+'`'
  if i.startswith('N-1.1.2.2'): evidence+='；② WorkBuddy 物理方法（历史数值无效）'
  if i=='N-1.1.2.2.2': evidence+='；① NASA 温循（仅热疲劳部分）'
  elif i.startswith('N-3.2.6') or i=='N-5.3': evidence+='；① PagedAttention'
  elif i in ('N-3.1.4.1','N-3.1.5.1','N-3.1.5.2','N-3.2.8.2','N-3.2.8.3'): evidence+='；① FlashAttention/IO 只作相关依据'
  out.append(f'| {i} {label} | {evidence} | {known} | ③ {gap} |'.replace('\n',' '))
 OUT.write_text('\n'.join(out)+'\n',encoding='utf8');print('wrote',len(nodes),'nodes to',OUT)
if __name__=='__main__':main()
