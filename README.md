# IceSim · PoE2 风暴冰法循环模拟器

给一套冰环、冰墙、COA 彗星和霜焰解放的单击面板，估一段战斗内实际能打出几轮。另有独立的承伤模型，比较护盾充能、结界、残片和康复。

比如，“关霜焰多掉了两轮彗星，值不值？”先看同一段时间多出来的彗星伤害，再扣掉本来能打出的解放。换成很难冻结的目标再跑一次，判断选择是否会变。

**找攻略里的三份导入档和对应秒伤，直接看 [当前天赋与 3 级活动炸弹](guide/v6/README.md)。** 211 组可重跑，含 4 组施法速度对照、原表 195 组和 [12 组新旧对照](guide/v6/bomb3.tsv)。

**复算 1.0 冰法攻略请从 [攻略数据和运行说明](guide/README.md) 开始。** 里面有普通血盾、低血、一血、结界、大法师、第二个涂油和后续换装对照。原有命令仍使用 examples/demo.json 的虚构数字。

**自建档请用 version 2，按 [字段说明](MODEL.md) 填写 D.sources。** 旧版只对最终冰伤乘份数，保留供历史回放。见 [211 组变化](guide/v6/changes.tsv)。

**以下为通用示例。** 这是一套可修改假设的离线模型。程序不读游戏、账号或剪贴板，不访问网络。装备和技能改动需要先在 Solved Exile 等面板工具中得到对应的单击数据，再按字段填入。这里不解析角色链接，也不附带游戏数据库。

## 第一次运行

下载仓库 ZIP，解压后进入能看到 `icesim` 和 `examples` 的目录。用 Python 3.10 或以上版本，无需安装依赖。Windows 上如果找不到 `python`，可以换成 `py -3`。

```sh
python -B -m icesim --check
python -B -m icesim --compare off on --seed 42 --trials 200
python -B -m icesim --compare no_echo echo --seed 42 --trials 200
```

第一行校验输入。第二行从关霜焰改为开霜焰，第三行从只捡一遍结界残片改为允许捡第二遍。比较命令里的**左边是基准，右边是改动后**。

想让能运行 Python 的 AI 帮忙，给它这段话即可。更多例子见 [AI 使用说明](AI.md)。

> 读 README.md、MODEL.md 和 AI.md。只用仓库自带的虚构示例，先跑测试，再分别比较 off 和 on、hard_off 和 hard_on、no_echo 和 echo。固定同一批种子，报告每个方案的均值和波动范围，指出前提。没运行就直说，别把示例当成我的角色。

## 可以先试的八个场景

| 场景 | 变动 | 先看什么 |
|---|---|---|
| `off`、`on` | 戴着同一双手套，关、开霜焰 | 总伤害、彗星轮数、吃到冻结的解放次数 |
| `ball` | 关霜焰，另用天雷之珠，假设每次给六份供能 | 相对 off 多几轮彗星，扣掉了多少施法时间和蓝 |
| `hard_off`、`hard_on` | 极高冻结门槛下再比较一次 | 吃不到冰伤时的变化 |
| `no_echo`、`echo` | 连续挨打，比较残片是否能再次拾取 | 平均扛过几次，撑完全程的比例 |
| `recharge` | 在 echo 基础上再启用主动充能 | 回了多少盾，是否扛过最后一击 |

```sh
python -B -m icesim
python -B -m icesim --scenario on --trials 1 --trace
python -B -m icesim --compare off ball --trials 1000 --json
python -B -m unittest discover -s tests
```

单项输出中，`COA` 是触发成功的轮数，`discharge` 是解放总次数，`frozen` 是其中吃到冻结的次数。`p10-p90` 是不同轮次中间 80% 的结果，描述单场波动。配对差值的抽样误差单独见 JSON 的 `difference.se`。`higher` 只表示数值更大，断蓝时间更大往往更差。

## 换成自己的数值

1. 把 [虚构示例](examples/demo.json) 另存到自己的目录，命名如 `my-build.json`，把 `source` 改为 `custom`。保留原示例供测试。
2. 详读 [字段和假设](MODEL.md)，先填一套完整数据。不同技能的平均单击、冻结积蓄、消耗和元素占比都要换。没有可靠输入的字段，先列成假设。
3. 在 `scenarios` 下复制一组，只改一个变量。比如两组都用同样的冻结门槛和拾取率，只改 `glove`。改变装备时，重新算受影响的全部面板。
4. 运行 `python -B -m icesim my-build.json --check`，再运行 `python -B -m icesim my-build.json --compare off on --json`。用自己的场景名替换命令中的两个名字。

**哪些情况容易算错？** 把整轮伤害当单击，把对感电目标的加成算两遍，或者拿纯蓝配置常驻魔力风暴。也别把能扛几次小伤害直接换算成一击能扛多少。例子只演示用法。实际战斗还取决于冻结门槛、命中、走位、精魂、技能栏和回蓝。

如需反馈，建议提供最小可复现的虚构输入、程序版本和随机种子。角色导出、账号、私人路径、实际战斗日志请留在本机。
