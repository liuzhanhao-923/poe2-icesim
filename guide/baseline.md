# POE2 1.0 · 蓝焰解放与 COA 彗星冰法

> **旧版存档。** 本包回放仍按三异常面板筛选最终伤害、再乘冰伤份数。输入未保存每份基础对各系 Gain 和转化的贡献。这里保留原结果供核对，涉及解放的秒伤不能和按基础份数重算的结果混用。

这份包用于复算冰霜新星的换装收益。单次击中、技能消耗、冻结积蓄和人物面板由 Solved Exile 导出。事件模拟把它们按时间排进同一场战斗。结果适合比较换装方向，不代表游戏实测秒伤。

## 先跑四套

解压后进入此目录。Python 3.12.3 验过。伤害模拟只用 Python 标准库，没有联网、登录、下载角色的步骤。部分电脑的 Python 命令叫 python3。

~~~sh
python run.py
python run.py --list rhc rhl
python run.py rhc rhl --scene vMiss
python run.py rhc rhl --scene vB
python run.py rhc rhl --scene v30
python run.py rhc rhl --pick 0.60 --overlap 0.55 --runs 1200 --export compare.csv
~~~

不加参数时，30 秒平均每秒伤害依次约为 623 万、837 万、885 万和 836 万。先检查这四行，再换场景。命令行 dps 的单位是 1 点伤害/秒，表格把它除以一万。需要看击杀用时、蓝量和分项时请加 --export 和一个新的文件名。v10、v30 要看 killTime 和 killed，不能用目标生命除以 30 秒均值代替。

给 AI 复算时可以直接说“先读 README。用 run.py 比较 rhc、rhl、rhi 在 v、vHigh、vMiss、vB 和 v30 下的表现，同时列物理单击、剩余生命、护盾、精魂和技能栏。用同场景下的普通血盾汇流作分母。注明模拟限制，不把天梯装备出现次数当成因果证据。”

## 怎么找配置

- rplainM 是八栏法血普通血盾，rhw 是符文鞋＋卡古兰残片。rhc 是普通血盾＋元素汇流，rhl 是低血汇流，rhi 是一血汇流。基准装备有两枚全法戒指。
- tnaturalhc、tnaturalhl、tnaturalhi 把戒指退回普通黄戒。tcasterhc、tcasterhl、tcasterhi 用两枚无全法等级的孕育戒指。分别比较同一档位的三种生存体系。
- journey4 是过渡四孔，lastrplainMP 是毕业四孔。末尾加 N、D、C、W，分别表示单给冰环、手套、COA、冰墙加第五孔。以同组的四孔配置为基准。
- pagerhcCD 把冰墙第五孔换冷却回复，pagerhcCol 把 COA 第五孔换冰霜专精，pagebothrhc 两处一起换。按其他部位不变比较。
- tTwoceilingmxBism、pageWrJLfull、rcixStun 是更换多件后的普通、低血和一血。看 vNear50，基准 v 会把冰雪之心按始终靠近计入。
- aQeff、aQmana 为蓝承伤路线，分别用双效能和伤害辅助。每三秒挨 1,200 时，不开风暴跑 aQeff 的 vHit1200，起手开一次跑 aQeffstorm 的 vHold1200。aQice、aQfocus 是长杖大法师，区别在解放是否使用苦寒之意。
- 场景与配置是成对指定的。--list 显示可用配对。全部 404 个参与对照的配置另见 builds.csv。bossInputs.json 还有 99 个补充条目，供霜咬生效、增益消失、进出范围、受击及属性检验切换。不能把它们都算成独立配装。

## 伤害和资源

- 主表 v 每组 1,200 轮或按 cases.json 指定次数，起手存三个冰灌注，假定副手已铺。手放按 18% 的机会多走 0.32～1.45 秒。冰墙六段、彗星三段，每一段按 75% 命中。默认拾取 75%，击杀时间不含进图、前置施法和转阶段。
- 冻结门槛是用于比较的相对刻度。普通为 340，vHigh 为 680，vImmune 用极高门槛逼近冻不住。vMiss 把拾取改到 40%。vFive 只改变起手存量，没有凭空增加后续灌注。
- 内部伤害分项顺序为电、冰、火。解放按实际消耗的异常结算，冻结冰伤默认三份。v4 按四份冰伤计算。有玩家实测，涂冰霜韵律打 BOSS 时，解放消耗冻结可打出四份冰伤。仓库只提供模拟，未收录玩家实测记录。手放供能、感电、冰墙重叠、火灌注、触发冷却、残片拾取、冻后再冻结等都是模型假设。
- 主表只看冰环、冰墙、彗星和解放的击中，祈求另计。没有把点燃持续伤害、霜焰或活动炸弹自身伤害加上去。30 秒主表不提前给敌人低血，也不计霜咬。vB 只在对应技能完成冻结后启动 9 秒霜咬，vBH 还会把门槛翻倍。v10、v30 分别给目标一千万、三千万生命，并在剩 35% 时计敌人低血。
- 元素汇流在主表每 8 秒随机重抽，c4、c12、c15 用于敏感性对照。vNear 是目标在身边的假设比例。vWind 是目标处在减抗区域的假设比例。不能据此证明飓风辅助能够独立触发戒指，也不能把每颗龙卷都算作全程覆盖。
- 盾组假定持续吃到魔力风暴增益，vHold 只开一次。纯蓝单独模拟耗蓝和承伤。freqSpill 是至少一次蓝承担不了指定伤害的轮次占比，无法直接推出死亡率。物理最大单击与连续受击是分开估算的，未把闪避、偏转或控制直接相加。
- 这批是数值快照。更换装备、天赋或技能需要先用 Solved Exile 重新导出受影响的单击、消耗、时间及条件分支。不能只给最终数值乘上装备上写的百分比。

## 文件和校验

- replay.py 为事件模拟，cases.json 的每一项依次是配置、场景、参数和轮数。reference.json 保留 2,047 个组合的均值和模拟标准误。dps_se 衡量随机误差，不包含机制假设的误差。
- robust.py 换独立种子再跑 245 个组合。cross-check.csv 中 target=dps 的数值未除以一万，target=killTime 的单位是秒。P10 和 P90 是一局结果的分位点，不是均值的置信区间。普通与交叉对照的种子不同，均值会浮动。
- incoming.py 和 defense.json 是独立的 102 个受击场景。回复与结界每组 2,000 轮。闪避偏转每组 10,000 轮。五成存活表示能活过整串击中的单次伤害中位门槛。
- ladder-aggregates.json 只保留 poe.ninja 公开样本的分类计数。356 个候选中，332 个满足风暴编织者、冰环至少三个连接、COA 内有彗星。160 个蓝焰，其中能在霜焰看见解放的 28 个。其余 172 个是其他手套。按不同装备和路线主动抽样，分组可重叠，不代表全服流派占比。角色页也不能证明某个技能实战常开。
- 本包没有原始人物档、账号、会话、视频、个人路径或连接凭据。仅附重算所需的匿名数字、技能连法、样本汇总和小型脚本。

~~~sh
python run.py --check rhc rhl rhi
python run.py --check --workers 4
python robust.py --check --workers 4
~~~

第一条只验三套。第二条校验 2,210,400 轮主对照和敏感性对照。第三条另验 215,600 轮交叉对照。受击部分另需 NumPy，已在 2.5.5 验证。安装后运行 python run.py --defense 即可。需要更新文件时建议复制一份再改，--check 校验的是原始快照。

## 公开资料

- [冰霜新星](https://poe2db.tw/cn/Ice_Nova)　[霜焰](https://poe2db.tw/cn/Frostflame)　[元素解放](https://poe2db.tw/cn/Elemental_Discharge)
- [汲取元素](https://poe2db.tw/cn/Siphon_Elements)　[元素汇流](https://poe2db.tw/cn/Elemental_Conflux)　[苍白王谕](https://poe2db.tw/cn/Pale_Sovereigns_Demand)
- [poe.ninja 公开筛选入口](https://poe.ninja/poe2/builds/conquerorsofwraeclast?class=Stormweaver&skills=Ice+Nova%2CComet)

版本为 1.0。查阅以后赛季的动态页面时，请留意词条和技能是否改版。
