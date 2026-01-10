我的大作业：开源项目分析网站
这是啥？
我做了一个能分析GitHub项目“健康状况”的网站。比如你选了Vue.js，它就能告诉你：

有多少人在开发

他们合作得好不好

项目“健康分”多少

万一核心开发者跑了会怎样

怎么用？
三步搞定：

1. 先装需要的包
bash
pip install -r requirements.txt
（等一会儿，它会自动装好需要的库）

2. 下载数据（第一次用需要）
bash
python data_fetcher.py
这个会从网上把数据下载下来，可能要等几分钟。

3. 启动网站
bash
python dash_board.py
4. 打开浏览器
输入：http://127.0.0.1:8050

文件都是干啥的？
data_fetcher.py - 从网上下数据的

analyzer.py - 分析数据，算各种指标的

dash_board.py - 主程序，做网站的

visualizer.py - 画图表的

requirements.txt - 需要的Python包列表

能看哪些项目？
现在能看三个：

Vue.js（前端框架）

CPython（Python解释器）

VSCode（代码编辑器）

可能会遇到的问题
1. 说缺库
运行这个：

bash
pip install dash pandas plotly networkx requests
2. 下载数据很慢
正常，因为要从GitHub下载数据，等等就好。

3. 网页打不开
看看是不是输错了地址

确保python dash_board.py还在运行

换个浏览器试试

我学到了啥
Python真的能做网站

数据从下载到分析再到展示的完整过程

遇到bug要耐心找（我找了好久！）

联系方式
姓名：师旭辉

学号：10245501467

有问题可以发邮件：3225638393@qq.com

注意：第一次运行需要联网下载数据，后面就不用啦！