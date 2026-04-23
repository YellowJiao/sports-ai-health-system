# 体育健康智能诊断与个性化处方系统

基于双核架构的中学生体育健康智能诊断与个性化运动处方生成系统。

## 项目简介

本系统针对中学生体育健康检测数据，运用双核架构（本地规则引擎 + AI智能分析）实现自动化健康诊断与个性化运动处方生成。

## 系统架构

```
┌─────────────────────────────────────────────────────────┐
│                      Streamlit UI                        │
├─────────────────────────────────────────────────────────┤
│                      core_engine.py                      │
├──────────────┬──────────────────────┬──────────────────┤
│ module_1     │ module_2             │ module_3          │
│ 数据清洗模块  │ 分组处理模块          │ AI智能分析模块     │
├──────────────┴──────────────────────┴──────────────────┤
│                      module_4                          │
│                      数据导出模块                         │
└─────────────────────────────────────────────────────────┘
```

## 核心模块

| 模块 | 功能 |
|------|------|
| module_1_cleaner.py | 数据清洗与标准化处理 |
| module_2_grouper.py | 学生数据分组与分类 |
| module_3_ai_agent.py | AI智能诊断与处方生成 |
| module_4_exporter.py | 结果数据导出与报告生成 |

## 技术栈

- **前端**: Streamlit
- **数据处理**: Pandas, OpenPyXL
- **AI接口**: OpenAI API
- **规则引擎**: 本地规则配置（CSV格式）

## 快速开始

### 1. 安装依赖

```bash
pip install -r temp_data/requirements.txt
```

### 2. 配置API密钥

在 `temp_data/config.json` 中配置你的 OpenAI API 密钥。

### 3. 运行系统

```bash
streamlit run app.py
```

## 数据规则

系统支持以下体育项目评分规则：

- 50米跑
- 800米跑 / 1000米跑
- 一分钟仰卧起坐
- 引体向上
- 立定跳远
- 坐位体前屈
- BMI指数

规则文件位于 `rules/` 目录，采用CSV格式存储。

## 项目结构

```
├── app.py                    # Streamlit主应用
├── core_engine.py            # 核心引擎
├── module_1_cleaner.py       # 数据清洗
├── module_2_grouper.py       # 数据分组
├── module_3_ai_agent.py      # AI分析
├── module_4_exporter.py      # 数据导出
├── prompts.py                # AI提示词
├── exercise_db.py            # 运动数据库
├── rules/                    # 评分规则
├── ui_components/            # UI组件
└── temp_data/                # 配置文件
```

## License

MIT License
