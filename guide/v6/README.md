# 蓝焰冰环 V6 复算

想看刷图天赋换了什么、三档击杀回蓝的代价和后期路线，先看 [8 张对照表](results.tsv)。表中伤害单位为万／秒，脚本打印的是每秒伤害原值。模拟只估算指定战斗条件下的输出。

## 和攻略里的三份导入档对照

三份新档都用 **3 级活动炸弹**，直接跑下表最后一列。保留原表结构和命令，伤害按新的解放算法复算。第二根长杖在 Items → Weapon Set → II，两把双手杖各占一组。

| 参考档（PoB2 和 Solved Exile 通用） | 原表宝石等级 | 普通王秒伤变化 | 3 级档复算键 |
|---|---:|---:|---|
| [95 黄腰带](https://pobb.in/gim0LQNboY2X) | 18 | +0.24% | YBomb3/mid |
| [98 天神之音](https://pobb.in/0Z0wiF4znpts) | 20 | +0.13% | VBomb3/mid |
| [98 天神之音＋妄想症](https://pobb.in/BlnLR2FouPD4) | 20 | +0.21% | MBomb3/mid |

用 3 级主要为了省蓝。三档中活动炸弹这一颗的单次面板消耗分别从 110、133、133 降到 23。这里的等级指宝石本身，面板包含装备加成。模拟会扣除消耗，不计炸弹本身的击中。秒伤差距很小，不能据此推断低等级宝石直接增伤。详见 [12 组逐项对照](bomb3.tsv)，涵盖普通王、难冻王、站桩和残片拾取 35%。第六章的 95 级法血路线表沿用 20 级，与黄腰带分开看。

## 解放怎么计算

[逐场景新旧差值](changes.tsv) 的单位为点／秒。本批蓝焰档按单解放模拟，点燃是触发前提。先取 Solved Exile 已算转化和额外获得的完整三系面板。消耗冻结时按三份完整面板，冰霜韵律四份，否则一份。只保留对应已消耗异常的元素输出，不重新归一化。解放能打出电伤时，结算承伤倍率先扣一层感电，双层可剩一层。其他技能不提前扣。

这是待继续实测的假设，尤其是重复份的火、电输出。没有推及双解放触发顺序或混沌伤害。上版的 [分系输入](discharge.json) 仅供追溯，当前直接使用面板占比。

冻结状态仍沿用原循环的综合倍率 1.187，未把气候变化等条件词缀重新拆成独立分系收益。涂油和换装数字是同条件模拟。旧结果可在 [改动前版本](https://github.com/liuzhanhao-923/poe2-icesim/tree/ee2752914aad7ee0700a50f511fa7e4ecad0045c/guide/v6) 查看。

## 在仓库根目录运行

用 Python 3.12 标准库，下载整个仓库或把本目录的 replay.py、discharge.py、discharge.json 和 inputs.json.gz 放一起。无需登录、安装依赖或解压旧版。

```sh
python guide/v6/check.py
python guide/v6/replay.py
python guide/v6/replay.py --list
python guide/v6/replay.py YBomb3/mid VBomb3/mid MBomb3/mid
python guide/v6/replay.py YK6DefNextVolt/mid VK6Fix2NextArc/mid MK6DefNextShell/mid
python guide/v6/replay.py VIce/hard VBase/hard --rounds 100
python guide/v6/replay.py --all --workers 4
```

默认跑 95 级法血普通汇流围城、普通汇流范围集中、低血汇流处决 III。默认轮数下逐项校验参考秒伤，误差超过 0.01 点时返回非零退出码。指定轮数仅作试跑，不校验。

## 怎么找对照

| 配置前缀 | 对照 |
|---|---|
| YDefNextVolt、VFix2NextArc、MDefNextShell、YMb0 | 四套无击杀回复的蓝玉对照，均用 /mid |
| YBomb3、VBomb3、MBomb3 | 对应三份当前导入档，活动炸弹 3 级。每档可跑 /mid、/hard、/still、/poor |
| YK6DefNextVolt、VK6Fix2NextArc、MK6DefNextShell | 原表 95 黄腰带、98 天神之音、98 天神之音加妄想症 |
| YK6BaseVor、VK6Sim、MK6Sim | 同连法旧树。换成对应的 YK6Dyn、VK6Dyn、MK6Dyn 看只换跃动活力 |
| YK6Mb0、1、2、3、4、5 | 普通八栏、普通汇流、低血汇流、一血汇流、结界鞋、三件结界 |
| YK6Con、YK6Ring3、YK6Ring4 | 普通汇流解放连范围集中、高阶威慑五件和六件 |
| YK6Mod16、YK6Mod17 | 普通和低血冰环连范围扩大 II |
| YMod5、6、7、10、14、15 | 失去唯一普通蓝玉的旧版独立快照，分别为泉井身甲盾、泉井火Gain、冰环棱镜＋3、彗星棱镜＋3、冰环棱镜＋1 和＋2 |
| Y96、Y97 加 Kill / Rare / Dual / Prism | 三核心、四核心各配回蓝蓝玉、原蓝玉、时迭、冰环棱镜＋3 |
| V、M 加 Base / Blade / Gem / Ice | 两档 98 级的剧毒耐受、磨砺之刃、扎洛卡之赠加蓝玉、冰霜韵律。后面三种都失去常驻免毒 |

在配置名后加 /mid、/easy、/hard、/immune 选普通、易冻、难冻或冻不住。/still 为站桩，/poor 只捡 35% 残片，/crowd 关闭围城孤立增伤，/hold 魔力风暴只在起手开一次，/nobite 不计霜咬增益。每套可用场景以 --list 为准。

## 复算边界

共 211 组，包括 4 组保留施法速度的蓝玉对照、12 组 3 级活动炸弹对照和原有 195 组。原有数据含主线 151 组、时迭 16 组、头部涂油 16 组、保留的传奇替换 12 组。涂油 800 轮，其余 2400 轮，固定种子。每轮 30 秒，常规走位 18%，残片拾取 75%，彗星三段每段 75% 命中。涂油只与同轮数基准比较。冰霜韵律打王消耗冻结按玩家实测四份完整面板建模，仓库没有实测录像。

主配置开魔力残片，不点拾取残片回血或回蓝。蓝玉用一条击杀回复 2% 最大魔力替换施法速度。单体无小怪，不凭空给回蓝，收益只体现在刷图。唯一蓝玉被替换时不保留该词缀。威慑按两枚戒指的暴击标签计件。执政官覆盖率仅统计，伤害没有按空档扣减。

inputs.json.gz 是脱敏的 Solved Exile 数值快照，解压为 JSON 数组 [场景表, 面板表]。场景值依次为主面板键、战斗参数、轮数、上版参考秒伤和面板键映射。当前参考值从 changes.tsv 的新秒伤列加载。replay.py 从面板逐次模拟事件，参考值只用于比较。承伤面板和换词缀前的历史数据见结果表，脚本不重新计算装备面板。纯蓝、球杖和失神项链等仍用[原专题](../README.md)的独立基准。
