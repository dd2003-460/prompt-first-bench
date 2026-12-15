# origin: ai · spec-demo-v1 小结（2026-12-15）

## 结果
6 格跑完（27b 本地，temp=0，enable_thinking=false）：5/6 correct。
- direct 臂：3/3 全对（每题 0.3-0.5s，短输出直接给数）。
- hinted 臂：2/3。q1 判错。

## q1 判错的根因（已核一手输出 result/hinted-demo-q1-r1.json）
模型方法一明确算出 888（740+148=888），但 hint 让它多做了竖式验证，
max_tokens=200 在竖式中途截断，输出最后一个数字 token = 竖式里的 24。
run.py 的机械解析器"取最后一个纯数字 token"抓到了中间量。
**根因 = 预算截断（fixed.max_tokens 对 hinted 臂太小）× 解析器启发式弱点，不是模型算术错误。**

## 导出（两条，都是规范层面的）
1. **manifest.fixed 必须按最重臂设预算**：臂差异不只是 prompt，还改变输出长度分布。
   本例 direct 臂 65 字符 vs hinted 臂 307 字符（截断后）。fixed 按轻臂设 = 重臂静默截断。
2. **"取最后数字"解析器在多方法验证场景不可靠**：模型做双方法验证时，结尾常是第二种方法的
   中间量。改进方向：取"结论标记后"的数字（题面已要求最后一行只写数字，应优先匹配该模式），
   或截断检测（finish_reason=length 时该格标 unparsed 不计 correct）。
   本 demo 不修（目的是验证管道不是打磨解析器），登记为已知弱点。

## 管道验证结论（本实验的真正目的）
scaffold → manifest 声明 → run.py 按 grid 遍历 → 产物命名带变量值 → status 流转，
全链路跑通。LLM 调用 import 共享 harness 无复制。6 个 result 文件各自自描述
（arm/question/round/tokens/elapsed 都在文件内，不依赖脚本才知道是什么）。
