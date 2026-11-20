# <工具名>

一句话描述这个工具做什么。

## 用法

```bat
python main.py <输入> [-o 输出路径]
```

## 输入 / 输出

- 输入：（路径/格式，登记到 docs/data_content.md）
- 输出：

## 依赖

- （如无特殊依赖写"无"，Python 3.10+ 标准库）

## 测试

- 测试文件命名 `test_<模块>.py`（unittest 标准库，零新增依赖），放工具目录或 tests/ 子目录（子目录需 `__init__.py` 引导 sys.path，见 tools/annual_report_reader/tests/__init__.py 先例）
- 运行：`python -m unittest discover -s tools/<工具名> -t tools/<工具名> -p "test_*.py" -v`
- 红线落法参考：路径常量 mock 重定向临时目录 / 网络 client 全 fake（fail-loud）/ Flask 路由用 app.test_client() 进程内
