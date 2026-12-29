# 蓝焰冰环 V6 复算

想看刷图天赋换了什么、三档击杀回蓝的代价和后期路线，先看 [8 张对照表](results.tsv)。表中伤害单位为万／秒，脚本打印的是每秒伤害原值。模拟只估算指定战斗条件下的输出。

## 在仓库根目录运行

用 Python 3.12 标准库，下载整个仓库或把本目录的 replay.py 和 inputs.json.gz 放一起。无需登录、安装依赖或解压旧版。

```sh
python guide/v6/replay.py
python guide/v6/replay.py --list
python guide/v6/replay.py YK6DefNextVolt/mid VK6Fix2NextArc/mid MK6DefNextShell/mid
python guide/v6/replay.py VIce/hard VBase/hard --rounds 100
python guide/v6/replay.py --all --workers 4
```

默认跑 95 级法血普通汇流围城、普通汇流范围集中、低血汇流处决 III。默认轮数下逐项校验参考秒伤，误差超过 0.01 点时返回非零退出码。指定轮数仅作试跑，不校验。

## 怎么找对照

| 配置前缀 | 对照 |
|---|---|
| YK6DefNextVolt、VK6Fix2NextArc、MK6DefNextShell | 95 黄腰带、98 天神之音、98 天神之音加妄想症 |
| YK6BaseVor、VK6Sim、MK6Sim | 同连法旧树。换成对应的 YK6Dyn、VK6Dyn、MK6Dyn 看只换跃动活力 |
| YK6Mb0、1、2、3、4、5 | 普通八栏、普通汇流、低血汇流、一血汇流、结界鞋、三件结界 |
| YK6Con、YK6Ring3、YK6Ring4 | 普通汇流解放连范围集中、高阶威慑五件和六件 |
| YK6Mod16、YK6Mod17 | 普通和低血冰环连范围扩大 II |
| YMod5、6、7、10、14、15 | 失去唯一普通蓝玉的旧版独立快照，分别为泉井身甲盾、泉井火Gain、冰环棱镜＋3、彗星棱镜＋3、冰环棱镜＋1 和＋2 |
| Y96、Y97 加 Kill / Rare / Dual / Prism | 三核心、四核心各配回蓝蓝玉、原蓝玉、时迭、冰环棱镜＋3 |
| V、M 加 Base / Blade / Gem / Ice | 两档 98 级的剧毒耐受、磨砺之刃、扎洛卡之赠加蓝玉、冰霜韵律。后面三种都失去常驻免毒 |

在配置名后加 /mid、/easy、/hard、/immune 选普通、易冻、难冻或冻不住。/still 为站桩，/poor 只捡 35% 残片，/crowd 关闭围城孤立增伤，/hold 魔力风暴只在起手开一次，/nobite 不计霜咬增益。每套可用场景以 --list 为准。

## 复算边界

共 195 组，含主线 151 组、时迭 16 组、头部涂油 16 组、保留的传奇替换 12 组。涂油 800 轮，其余 2400 轮，固定种子。每轮 30 秒，常规走位 18%，残片拾取 75%，彗星三段每段 75% 命中。涂油只与同轮数基准比较。冰霜韵律打王消耗冻结按玩家实测四份冰伤建模，仓库没有实测录像。

主配置开魔力残片，不点拾取残片回血或回蓝。蓝玉用一条击杀回复 2% 最大魔力替换施法速度。单体无小怪，不凭空给回蓝，收益只体现在刷图。唯一蓝玉被替换时不保留该词缀。威慑按两枚戒指的暴击标签计件。执政官覆盖率仅统计，伤害没有按空档扣减。

inputs.json.gz 是脱敏的 Solved Exile 数值快照，解压为 JSON 数组 [场景表, 面板表]。场景值依次为主面板键、战斗参数、轮数、参考秒伤和面板键映射。replay.py 从面板逐次模拟事件，参考值只用于比较。承伤面板和换词缀前的历史数据见结果表，脚本不重新计算装备面板。纯蓝、球杖和失神项链等仍用[原专题](../README.md)的独立基准。
