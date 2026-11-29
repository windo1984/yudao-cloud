# yudao-cloud 物理数据模型（PowerDesigner PDM）

按模块分包（Package）的 PowerDesigner 物理数据模型，表 / 列 / 主键 / 注释 / 表间关系全部由真实库结构推导。

| 项目 | 值 |
| --- | --- |
| 模型文件 | `yudao-cloud.pdm`（PowerDesigner 16.5，Target = PostgreSQL 9.x） |
| 数据来源 | PostgreSQL `192.168.101.100:5432/yudao-cloud`（后端 `yudao-ds-all-pgsql.yaml` 指向的库） |
| 规模 | 22 个模块包、626 张表、10042 个字段、626 个主键、1621 条表间关系 |
| 生成脚本 | `tools/extract_schema.py`（抽结构）、`tools/gen_pdm.py`（生成 PDM） |

## 目录结构

```
models/
├─ yudao-cloud.pdm      # 主模型：22 个 Package，每包一张物理图
├─ relations.csv        # 1621 条关系的明细（子表/子列 → 父表/父列 + 匹配规则 + 是否跨模块）
├─ schema.json          # 抽取到的库结构快照（再生成 PDM 的输入）
├─ preview/             # 22 张 PNG 预览（模块 × 一张图，方便不开 PD 时先看）
└─ tools/
   ├─ extract_schema.py # 连库抽表/列/主键/注释，并用 Java DO 类补注释
   ├─ gen_pdm.py        # 由 schema.json 生成 PDM（分包、建表、建关系、画图）
   ├─ check_pdm.py      # 校验 PDM：悬空引用 / 关系列归属 / 符号悬空 / 表符号重叠
   ├─ preview_pdm.py    # 把 PDM 里的物理图渲染成 PNG
   └─ diagram_prefs.txt # 图形显示偏好（沿用本机已有 PDM 的设置）
```

## 模块分包

| 包 | 库 schema | 表数 | 关系数 |
| --- | --- | ---: | ---: |
| 系统管理 system | public（`system_*`） | 32 | 49 |
| 基础设施 infra | public（`infra_*`、`yudao_demo*`） | 16 | 18 |
| 工作流 bpm | bpm | 53 | 14 |
| 客户关系 crm | crm | 21 | 59 |
| ERP 企业管理 erp | erp | 33 | 110 |
| 财务管理 fms | fms | 30 | 75 |
| 人力资源 hrm | hrm | 50 | 106 |
| 即时通讯 im | im | 17 | 41 |
| 物联网 iot | iot | 27 | 35 |
| 生产制造 mes | mes | 133 | 523 |
| 办公协同 oa | oa | 48 | 120 |
| 支付 pay | pay | 14 | 41 |
| 项目管理 pms | pms | 33 | 99 |
| 报表 report | report | 2 | 2 |
| 仓储管理 wms | wms | 16 | 42 |
| 人工智能 ai | ai | 32 | 100 |
| 会员中心 member | member | 12 | 22 |
| 微信公众号 mp | mp | 8 | 18 |
| 商品中心 product | product | 9 | 26 |
| 交易中心 trade | trade | 15 | 58 |
| 营销中心 promotion | promotion | 23 | 60 |
| 数据统计 statistics | statistics | 2 | 3 |

**包内再拆图（按稀疏度自适应）**：单个包超过 25 张表就先按两段前缀分家族（`SPLIT_MIN=25`），然后**每张图实际画一遍**：只要这张图的连线数超过 12 条（或交叉超过 20 处），就把它的表按前缀再拆深一段重画，直到够干净或前缀拆到第 6 段为止（`EDGE_MAX=12`、`CROSS_MAX=20`、`MAX_DEPTH=6`）。共 22 个包 / **232 张物理图**。

- 之所以卡“连线数”而不是只卡交叉数：用户要的是 `base_province → base_city → base_area` 那种**稀疏竖链**观感。线一多，即使不交叉也会在表框之间形成一簇平行线、中段标签互相压叠。按每图 ≤12 条线拆，画出来就是参考图那种“一张图几条竖线”的样子。

- 拆的是**图**不是包：表仍归属同一个 Package，所以每张子图能直接容纳整张表对象，不需要 shortcut。
- 子图的表 = 本组表 + **本组表的父表**（父表要一起画才能连线）；不并子表，否则像 `mes_md_item` 这种被全模块引用的主数据表会把整张图撑成大杂烩。
- 每条关系只在“子表所属组”的那张图里画一次，所以 1621 条关系一条没丢。
- 跨模块引用（如 `tenant_id → system_tenant`、`user_id → system_users`）仍只保留 Reference 对象、不画跨包连线，明细在 `relations.csv`。
- 好处是“干净的不动、乱的才拆”：本来 0 交叉的家族保持一张大图（少翻页），只有网状的那几张会被拆成 2~3 张小图。

## 注释怎么来的

库里大部分表 / 列没有 `COMMENT`（只有 61 张表、738 个列有），所以生成时做了补全：

1. 优先用数据库 `obj_description` / `col_description`；
2. 缺失时从各模块 `dal/dataobject/**/*DO.java` 解析：`@TableName` 取表名、类 Javadoc 取表注释、字段 Javadoc 取列注释（`@TableField("x")` 会按显式列名映射）；
3. 仍缺失的公共字段按约定补（`creator 创建者`、`create_time 创建时间`、`deleted 是否删除`、`tenant_id 租户编号` 等）；
4. Flowable 的 `act_*` 表没有 DO 类，统一标注为「Flowable 流程引擎表」。

结果：表注释 569/626，列注释 9281/10042（Flowable 表占掉大部分缺口）。

## 表间关系怎么来的

**库中没有任何外键约束**（`information_schema.table_constraints` 里 FK 数量为 0），所以关系是按列名推断的，规则按优先级依次尝试：

1. `parent_id` → 本表自关联（树形结构，dept / menu / category 等），24 条；
2. 列名去掉 `_id` 后的词与表名精确匹配（含单复数归一）→ 8 条；
3. 命名习惯别名：`user_id` / `xxx_user_id`、`tenant_id`、`dept_id`、`menu_id`、`role_id`、`post_id`、`dict_type` 等直接映射到对应主表（营销域 `trade` / `product` / `promotion` / `member` 中的 `user_id` 指向 `member_user`，其余指向 `system_users`）→ 766 条；
4. 后缀匹配 `*_<词>`（含复数），按「同 schema 优先 > 父表名是子表名前缀（订单头→订单行）> 名称更短」打分，同分多候选时宁缺毋滥 → 823 条。

共 1621 条关系，其中跨模块 776 条。逐条明细见 `relations.csv`（含匹配规则列，可据此复核）。

未匹配的 `*_id` 列 197 个（占 11%），主要是 `biz_id`、`app_id`、`client_id`、`request_id`、`source_doc_id`、`process_instance_id`（Flowable 运行时表）这类没有对应主表的业务标识，故意不猜。

## 打开与再生成

- 用 PowerDesigner 打开 `yudao-cloud.pdm`。目标 DBMS 用的是本机已安装的 `PostgreSQL 9.x`，正常情况下直接可开，不会再有 DBMS 提示（原因见上一节）。
- 只想要某个模块的独立模型：在浏览器里右键该 Package → `Export Package` / 复制到新模型。
- 不想开 PD 先看效果：`preview/<模块>.png` 是同一批图的 PNG 渲染（由 `preview_pdm.py` 生成），表框位置、大小、连线与 PDM 中的坐标一致，图面内容也按新样式只画「表名 + 表注释」。
- 改完重跑一遍校验：

```bash
python models/tools/check_pdm.py        # 悬空引用 / 关系列归属 / 符号 / 表框重叠
```

- 库结构变了以后重跑：

```bash
python models/tools/extract_schema.py        # 重新抽 schema.json（需要能连上库）
python models/tools/gen_pdm.py               # 重新生成 pdm 与 relations.csv（含拆图、布局、走线）
python models/tools/check_pdm.py             # 悬空引用 / 关系列归属 / 符号 / 表框重叠 / DefaultDiagram
python models/tools/check_line_box.py        # 有没有连线从表框中间穿过去（应为 0）
python models/tools/count_crossings.py       # 每张图的连线交叉数
python models/tools/preview_pdm.py           # 重新出 PNG 预览（一张图一个 png）
```

脚本内的库连接信息在 `extract_schema.py` 顶部 `PG` 常量里。坐标全部由 `gen_pdm.py` 自己算，不再依赖 PD 的 AutoLayout（那会把表框撑大、连线还会从表框下面穿过）。

## 目标 DBMS 与打开方式

模型的目标 DBMS 是 **PostgreSQL 9.x**（`PGSQL9`），不是 15。原因是 **PowerDesigner 打开时会校验目标 DBMS 是否已安装**：本机 PD 16.5.3982 的 `Resource Files\DBMS` 里只有 `pgsql7/8/9.xdb`，模型若声明 `PostgreSQL 15`，PD 会直接拒绝打开。库里的类型名（`bigint` / `timestamp` / `numeric(14,4)` 等）已原样写进字段，与目标 DBMS 只是校验口径不同，不影响任何结构信息。

换到别的机器上如果装的是更高版本的 PostgreSQL DBMS 资源，改 `gen_pdm.py` 顶部四个常量即可：

```python
DBMS_NAME = "PostgreSQL 9.x"           # 目标 DBMS 显示名，必须与本机 .xdb 里的 Name 一致
DBMS_CODE = "PGSQL9"                   # 同上，.xdb 里的 Code
DBMS_ID   = "83063C86-4E0A-4954-BF00-620C0D0F02D8"   # .xdb 里的 ObjectID
DBMS_FILE = "pgsql9.xdb"               # .xdb 文件名
```

另一个坑已经踩过并修掉：模型级的 `<c:TargetModels>` 节点是 **必需** 的，缺了它 PD 只报 `PowerDesigner failed to read the file`，没有任何细节，整个文件直接打不开（内容再对也没用）。生成器现在会输出该节点，`SessionShortcuts` 指向模型里的 DBMS Shortcut。

生成结果已在 PowerDesigner 16.5.3982 里实际打开验证：22 个包、232 张物理图、626 张表、1621 条关系全部加载正常，中文表名/列注释、主键、关系方向（子表 → 父表，`0..*`）都对。

## 图面样式（只显示表名 + 表注释）

样式对齐 `fighter-doc\12.云原生\模块\支付\dax-pay\models\dax-pay.pdm` 的观感（`base_area` / `base_street` 那种小卡片）：

- 表框**只显示两行**：标题行是英文表名，正文行是中文表注释；列、主键、索引、触发器全部不在图上显示（完整列信息仍在模型的 Table 对象里，双击表即可看到）。
- 表框尺寸固定 **宽 180mm × 高 150mm**（PD 内部 1 单位 = 1/1000 英寸，即 `7087 × 5906`），626 个表符号尺寸完全一致。
- 连线标签显示外键列名（如 `area_code`、`parent_id`），Reference 的 Code 仍是唯一的 `fk_<子表>_<列>`。

### 布局与连线（尽量少交叉、绝不穿表）

目标是照 dax-pay 那种观感：父子上下对齐、一条竖线下来，不要横穿全图的乱线。坐标由 `gen_pdm.py` 自己算，四步：

1. **分层**：按关系做 SCC 缩点再算层级（父表在上、子表在下）。
2. **排布 + 局部搜索**：同层表按行排（每行最多 **3** 张，行少则每根连线都短），再以“实际画出来的交叉数”为目标做相邻交换爬山，保留最优。
3. **端口对准**：每张表边的入线点不按等分放，而是**对准对端表的横坐标**（夹在自己表框之内、保序去重叠）——大量连线因此退化成一条竖线，横线也短。
4. **正交走线**：横线只走行间走廊（每条线在走廊里占一条独立 y，按跨度排序分槽），竖线只在表中点/端口处的空隙里走；跨 2 层以上的长线改走图左右外侧的独立竖直通道，绝不从表堆中间穿过去。跨行的长线开关是 `WIDE_BUS`（默认关；试过开启，会在图左右边缘形成很密的平行束，反而更像“乱线”，已回退）。

再加上「交叉超阈值就自适应拆图」（见上文），效果（`tools/count_crossings.py` 逐段计数）：

| 指标 | 最初（一个包一张图） | 现在 |
| --- | --- | --- |
| 图的张数 | 22 | 232 |
| 连线交叉总数 | 18235 | **325** |
| 单图最多交叉 | 5773 | 23（`wms`，16 张表） |
| 穿过表框的线段 | 有 | **0**（`check_line_box.py` 逐段采样校验） |

232 张图里 **166 张是 0 交叉**，**212 张在 5 处以内**，只有 7 张超过 10 处（`wms`、`mes_wm_misc_issue`、`mes_wm_item_consume` 等本身就是多父表网状的）。

这些行为由 `tools/diagram_prefs.txt`（从 dax-pay.pdm 抽出的显示偏好，约 23KB）和 `gen_pdm.py` 顶部常量共同决定：

| 常量 / 偏好 | 值 | 作用 |
| --- | --- | --- |
| `TABLE_W` / `TABLE_H` | 7087 / 5906 | 表框宽高（1/1000 英寸 = 180×150mm） |
| `GAP_X` / `GAP_Y` | 2600 / 3000 | 列间距 / 行间走廊高度（横走线在这里分槽） |
| `MAX_COLS` | 3 | 一行最多几张表（越小线越短、交叉越少） |
| `SPLIT_MIN` / `EDGE_MAX` / `CROSS_MAX` / `MAX_DEPTH` | 25 / 12 / 20 / 6 | 超过 25 张表才拆图；单张图**连线超 12 条**或交叉超 20 处就按前缀再拆一段，最多拆到第 6 段前缀 |
| `Table.DisplayName` | Yes | 标题显示表名 |
| `Table.Columns` | No | 不显示列 |
| `Table.Comment` | Yes | 正文显示中文注释 |
| `Reference.DisplayName` | Yes | 连线显示外键列名 |
| 填充 / 边框 / 字体 | `16570034` / `12615680` / 新宋体 8 号 | 浅蓝卡片观感 |

要改框尺寸（比如按像素算），只改 `TABLE_W`/`TABLE_H` 后重跑 `gen_pdm.py` 即可；要改显示项，改 `tools/diagram_prefs.txt` 里的 `Table.*` / `Reference.*` 行。

### 踩过的坑：折线点必须再包一层括号

`ReferenceSymbol` 的折线写在 `<a:ListOfPoints>` 里，格式必须**双层括号**：

```xml
<a:ListOfPoints>((x1,y1),(x2,y2),(x3,y3))</a:ListOfPoints>
```

写成单层 `(x1,y1),(x2,y2)` 时 PD 不报错、照样能打开，但加载时会判定折线无效并**重算成两点直线**——于是所有连线变成从表框正中直穿而过的斜直线，看起来“交叉满天飞、到处穿框”。用 COM 打开再 `Save()` 可以验证：双层括号的 845 条折线保存后原样保留（PD 只会把共线的重复点合并），单层括号的则全部被压成 2 点。`gen_pdm.py` 现在直接输出双层括号，重跑后建议按这个办法抽查一次。

## 已知边界

- **少数子图仍有交叉**：`wms`（16 表，23 处）、`mes_wm_misc_issue`（10 表，21 处）这类“单据主表 + 明细 + 主数据”的多父表网状结构，几何上排不到零交叉；其余 225 张在 5 处以内，其中 166 张为 0。
- **bpm 包连线少**：该 schema 里 39 张是 Flowable 运行时表（`act_*`），列名是 `PROC_INST_ID_`、`TASK_ID_` 这种大写加尾下划线风格，不符合 yudao 的 `xxx_id` 命名，没有参与自动推断；它们的表名/列名照样进模型，只是不打连线。
- 关系是**按命名推断**的，不是库里真实的外键（库里一个 FK 都没有）。宁可少画也不乱画：`*_id` 找不到唯一候选时就不建引用，共 197 个列属于这种情况，见上文。
- 跨模块引用只在子表所在包里存着 Reference 对象；父表在别的包，所以图中不画跨包连线（画了会变成跨图悬挂符号），要看跨模块关系请查 `relations.csv` 的「跨模块=Y」。
- 列注释来自 Java DO 的 javadoc，个别字段 javadoc 里带 `{@link Xxx}` 的已在生成时清洗成类名；表名/列名在图上按 180mm 宽度显示，过长时 PD 自己会截断显示，完整文本仍在 Name/Code 属性里。





