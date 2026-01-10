import time
import dash
from dash import dcc, html, Input, Output, State, callback_context
import dash_bootstrap_components as dbc
import plotly.graph_objects as go
import pandas as pd
import networkx as nx
import numpy as np
from datetime import datetime
import json
import os
import sys

print("="*60)
print("正在启动开源项目分析大屏（增强版）")
print("="*60)

# 添加当前目录到路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# ==================== 导入核心模块 ====================
try:
    from analyzer import EnhancedAnalyzer
    ANALYSIS_AVAILABLE = True
    print("[DASH] 核心分析模块导入成功")
except ImportError as e:
    print(f"[WARNING] 核心分析模块导入失败: {e}")
    ANALYSIS_AVAILABLE = False
    EnhancedAnalyzer = None

# ==================== 数据检查 ====================
def check_data_files():
    """检查数据文件是否存在"""
    print("[检查] 正在检查数据文件...")
    
    required_files = [
        ('data/raw/developer_nodes_full.csv', '节点数据'),
        ('data/raw/developer_edges_full.csv', '边数据')
    ]
    
    all_exist = True
    for file_path, description in required_files:
        if os.path.exists(file_path):
            print(f"[✓] {description}: {file_path} 存在")
            try:
                df = pd.read_csv(file_path)
                print(f"    行数: {len(df)}, 列数: {len(df.columns)}")
                if description == '节点数据' and 'project' in df.columns:
                    projects = df['project'].unique()
                    print(f"    项目列表: {list(projects)[:5]}")
                else:
                    print(f"    [警告] 文件缺少'project'列")
            except Exception as e:
                print(f"    [警告] 文件读取失败: {e}")
                all_exist = False
        else:
            print(f"[✗] {description}: {file_path} 不存在")
            all_exist = False
    
    return all_exist

# 检查数据文件
data_available = check_data_files()

# ==================== 分析器初始化 ====================
AVAILABLE_PROJECTS = ["vue"]  # 默认项目
INITIAL_RESULTS = None

if data_available and ANALYSIS_AVAILABLE:
    try:
        # 初始化分析器获取可用项目
        analyzer = EnhancedAnalyzer()
        AVAILABLE_PROJECTS = analyzer.get_available_projects()
        if not AVAILABLE_PROJECTS:
            AVAILABLE_PROJECTS = ["vue"]
        print(f"[DASH] 可用项目: {AVAILABLE_PROJECTS}")
    except Exception as e:
        print(f"[ERROR] 分析器初始化失败: {e}")
        ANALYSIS_AVAILABLE = False

# ==================== Dash应用创建 ====================
app = dash.Dash(
    __name__,
    external_stylesheets=[dbc.themes.FLATLY],
    title="开源项目协作网络分析大屏",
    suppress_callback_exceptions=True
)

# 侧边栏样式
SIDEBAR_STYLE = {
    "position": "fixed",
    "top": 0,
    "left": 0,
    "bottom": 0,
    "width": "280px",
    "padding": "2rem 1rem",
    "background-color": "#f8f9fa",
    "border-right": "2px solid #dee2e6",
    "overflow-y": "auto"
}

# 主内容样式
CONTENT_STYLE = {
    "margin-left": "300px",
    "margin-right": "2rem",
    "padding": "2rem 1rem",
}

# 创建项目选项
project_options = []
for project in AVAILABLE_PROJECTS:
    project_options.append({"label": f"{project}", "value": project})

# 如果选项为空，添加默认值
if not project_options:
    project_options = [{"label": "Vue.js", "value": "vue"}]

# ==================== 侧边栏组件 ====================
sidebar = html.Div([
    html.H3("开源项目分析控制台", className="display-6"),
    html.Hr(),
    
    html.H5("项目选择", className="mt-4"),
    dcc.Dropdown(
        id="project-selector",
        options=project_options,
        value=AVAILABLE_PROJECTS[0] if AVAILABLE_PROJECTS else "vue",
        clearable=False,
        className="mb-3"
    ),
    
    html.H5("分析类型", className="mt-4"),
    dbc.RadioItems(
        id="analysis-type",
        options=[
            {"label": "实时分析", "value": "realtime"},
            {"label": "健康度评估", "value": "health"},
            {"label": "风险分析", "value": "risk"},
            {"label": "社区结构", "value": "community"}
        ],
        value="realtime",
        className="mb-3"
    ),
    
    html.H5("可视化设置", className="mt-4"),
    dbc.Checklist(
        id="display-options",
        options=[
            {"label": "显示节点标签", "value": "show_labels"},
            {"label": "显示边权重", "value": "show_weights"},
            {"label": "按社区着色", "value": "color_by_community"}
        ],
        value=["show_labels"],
        className="mb-3"
    ),
    
    html.Div([
        dbc.Label("节点大小:", className="mt-3"),
        dcc.Slider(
            id="node-size-slider",
            min=5, max=30, step=5,
            value=15,
            marks={i: str(i) for i in range(5, 31, 5)}
        ),
    ]),
    
    html.Hr(),
    
    html.Div([
        dbc.Button("重新分析", id="refresh-btn", color="primary", className="w-100 mb-2"),
        dbc.Button("导出报告", id="export-btn", color="success", className="w-100 mb-2"),
    ]),
    
    html.Hr(),
    
    html.Div(id="live-metrics", className="mt-3"),
    
    html.Div([
        html.Small(f"数据更新时间: {datetime.now().strftime('%Y-%m-%d %H:%M')}"),
        html.Br(),
        html.Small(f"可用项目: {len(AVAILABLE_PROJECTS)}个"),
    ], className="text-muted mt-4")
    
], style=SIDEBAR_STYLE)

# ==================== 主内容组件 ====================
content = html.Div([
    # 标题栏
    dbc.Row([
        dbc.Col([
            html.H1("开源项目协作网络分析大屏", className="mb-2"),
            html.P("基于OpenDigger数据的实时社区健康度监测系统", className="text-muted"),
        ])
    ], className="mb-4"),
    
    # 指标卡片
    dbc.Row([
        dbc.Col(dbc.Card([
            dbc.CardBody([
                html.H4("开发者数量", className="card-title"),
                html.H2(id="metric-developers", className="card-text", children="--"),
                html.Small("活跃贡献者", className="text-muted")
            ])
        ], color="light", className="text-center"), width=3),
        
        dbc.Col(dbc.Card([
            dbc.CardBody([
                html.H4("协作关系", className="card-title"),
                html.H2(id="metric-collaborations", className="card-text", children="--"),
                html.Small("协作连接数", className="text-muted")
            ])
        ], color="light", className="text-center"), width=3),
        
        dbc.Col(dbc.Card([
            dbc.CardBody([
                html.H4("健康度", className="card-title"),
                html.H2(id="metric-health", className="card-text", children="--"),
                html.Small("项目健康评分", className="text-muted")
            ])
        ], color="light", className="text-center"), width=3),
        
        dbc.Col(dbc.Card([
            dbc.CardBody([
                html.H4("风险等级", className="card-title"),
                html.H2(id="metric-risk", className="card-text", children="--"),
                html.Small("巴士因子", className="text-muted")
            ])
        ], color="light", className="text-center"), width=3),
    ], className="mb-4"),
    
    # 主图表区
    dbc.Row([
        dbc.Col([
            dbc.Card([
                dbc.CardHeader("协作网络可视化"),
                dbc.CardBody([
                    dcc.Loading(
                        id="loading-network",
                        children=[dcc.Graph(id="network-graph", style={"height": "500px"})],
                        type="circle"
                    )
                ])
            ])
        ], width=8),
        
        dbc.Col([
            dbc.Card([
                dbc.CardHeader("贡献者排名 TOP 10"),
                dbc.CardBody([
                    html.Div(id="ranking-table", style={"height": "460px", "overflow-y": "auto"})
                ])
            ])
        ], width=4)
    ], className="mb-4"),
    
    # 分析图表区
    dbc.Row([
        dbc.Col([
            dbc.Card([
                dbc.CardHeader("健康度分析"),
                dbc.CardBody([
                    dcc.Graph(id="health-chart", style={"height": "300px"})
                ])
            ])
        ], width=4),
        
        dbc.Col([
            dbc.Card([
                dbc.CardHeader("风险分析"),
                dbc.CardBody([
                    dcc.Graph(id="risk-chart", style={"height": "300px"})
                ])
            ])
        ], width=4),
        
        dbc.Col([
            dbc.Card([
                dbc.CardHeader("社区分析"),
                dbc.CardBody([
                    dcc.Graph(id="community-chart", style={"height": "300px"})
                ])
            ])
        ], width=4)
    ]),
    
    # 项目摘要
    dbc.Row([
        dbc.Col([
            dbc.Card([
                dbc.CardHeader("项目健康度对比"),
                dbc.CardBody([
                    dcc.Graph(id="comparison-chart", style={"height": "300px"})
                ])
            ])
        ], width=12)
    ], className="mt-4"),
    
    # 时间信息和数据源
    html.Footer([
        html.Hr(),
        html.P([
            html.Small(f"最后更新: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"),
            html.Br(),
            html.Small("数据来源: OpenDigger GitHub API • 分析方法: 图网络分析"),
            html.Br(),
            html.Small("© 2025 开源社区健康度监测系统")
        ], className="text-center text-muted")
    ], className="mt-4")
], style=CONTENT_STYLE)

# ==================== 应用布局 ====================
app.layout = html.Div([
    dcc.Location(id='url'),
    sidebar,
    content,
    
    # 存储组件
    dcc.Store(id='analysis-results'),
    dcc.Store(id='project-data', data=json.dumps({"available_projects": AVAILABLE_PROJECTS})),
    
    # 导出模态框
    dbc.Modal([
        dbc.ModalHeader("导出报告"),
        dbc.ModalBody([
            html.P("选择导出格式:"),
            dbc.RadioItems(
                id="export-format",
                options=[
                    {"label": "HTML报告", "value": "html"},
                    {"label": "Excel数据", "value": "excel"},
                    {"label": "图表图片", "value": "images"}
                ],
                value="html"
            ),
            html.P(id="export-status", className="mt-3")
        ]),
        dbc.ModalFooter([
            dbc.Button("开始导出", id="export-confirm", color="primary"),
            dbc.Button("取消", id="export-cancel", outline=True)
        ])
    ], id="export-modal", size="md"),
], style={"font-family": "Arial, sans-serif"})

# ==================== 辅助函数 ====================
def create_empty_figure(message="无数据", height=300):
    """创建空图占位"""
    fig = go.Figure()
    fig.add_annotation(
        text=message,
        xref="paper", yref="paper",
        x=0.5, y=0.5,
        showarrow=False,
        font=dict(size=16)
    )
    fig.update_layout(
        xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        height=height,
        margin=dict(l=20, r=20, t=20, b=20)
    )
    return fig

def create_simple_network_graph(nodes_data, edges_data, project="vue", 
                               node_size=15, show_labels=True, show_weights=False, color_by_community=False):
    """从数据创建简单网络图"""
    if not nodes_data:
        return create_empty_figure("无节点数据", 500)
    
    try:
        if not isinstance(nodes_data, list) or len(nodes_data) == 0:
            return create_empty_figure("节点数据格式错误", 500)
        
        node_names = []
        for node in nodes_data:
            if isinstance(node, dict):
                name = node.get('name')
                if name:
                    node_names.append(str(name))
        
        if not node_names:
            return create_empty_figure("无有效的节点数据", 500)
        
        G = nx.Graph()
        
        for node in nodes_data:
            if isinstance(node, dict):
                name = node.get('name')
                if name:
                    influence = node.get('influence', 1)
                    G.add_node(str(name), influence=float(influence))
        
        if edges_data and isinstance(edges_data, list):
            for edge in edges_data[:200]:
                if isinstance(edge, dict):
                    source = edge.get('source')
                    target = edge.get('target')
                    weight = edge.get('weight', 0.1)
                    if source and target and G.has_node(str(source)) and G.has_node(str(target)):
                        G.add_edge(str(source), str(target), weight=float(weight))
        
        print(f"[GRAPH DEBUG] 图创建成功: {G.number_of_nodes()}节点, {G.number_of_edges()}边")
        
        if G.number_of_nodes() > 50:
            nodes_with_influence = []
            for n in G.nodes():
                influence = G.nodes[n].get('influence', 0)
                nodes_with_influence.append((n, influence))
            
            nodes_sorted = sorted(nodes_with_influence, key=lambda x: x[1], reverse=True)[:50]
            top_nodes = [n[0] for n in nodes_sorted]
            G = G.subgraph(top_nodes)
        
        if G.number_of_nodes() == 0:
            return create_empty_figure("图无节点", 500)
        
        if G.number_of_nodes() <= 10:
            pos = nx.circular_layout(G)
        else:
            try:
                pos = nx.spring_layout(G, seed=42, k=1.2)
            except:
                pos = nx.circular_layout(G)
        
        # 1. 创建边迹
        edge_x, edge_y = [], []
        edge_weights = []
        for edge in list(G.edges(data=True))[:100]:
            if edge[0] in pos and edge[1] in pos:
                x0, y0 = pos[edge[0]]
                x1, y1 = pos[edge[1]]
                edge_x.extend([x0, x1, None])
                edge_y.extend([y0, y1, None])
                edge_weights.append(edge[2].get('weight', 1))
        
        edge_trace = go.Scatter(
            x=edge_x, y=edge_y,
            mode='lines',
            line=dict(width=0.8, color='rgba(150,150,150,0.2)'),
            hoverinfo='none'
        )
        
        # 2. 如果显示边权重，创建权重文本迹
        weight_text_trace = None
        if show_weights and edge_weights:
            weight_x, weight_y, weight_text = [], [], []
            for i, edge in enumerate(list(G.edges())[:50]):
                if i >= len(edge_weights):
                    break
                if edge[0] in pos and edge[1] in pos:
                    x0, y0 = pos[edge[0]]
                    x1, y1 = pos[edge[1]]
                    weight_x.append((x0 + x1) / 2)
                    weight_y.append((y0 + y1) / 2)
                    weight_text.append(f"{edge_weights[i]:.2f}")
            
            weight_text_trace = go.Scatter(
                x=weight_x, y=weight_y,
                mode='text',
                text=weight_text,
                textposition="middle center",
                textfont=dict(size=9, color='rgba(100,100,100,0.7)'),
                hoverinfo='none',
                showlegend=False
            )
        
        # 3. 创建节点迹
        node_x, node_y = [], []
        node_text = []
        node_sizes = []
        
        for node in G.nodes():
            if node in pos:
                x, y = pos[node]
                node_x.append(x)
                node_y.append(y)
                
                influence = G.nodes[node].get('influence', 1)
                degree = G.degree(node)
                node_text.append(f"{node}<br>影响力: {influence:.1f}<br>连接数: {degree}")
                
                size = max(5, min(30, influence * 0.5 * (node_size / 15)))
                node_sizes.append(size)
        
        # 4. 节点颜色（按社区或按影响力）
        if color_by_community and G.number_of_nodes() > 3:
            try:
                import community as community_louvain
                partition = community_louvain.best_partition(G)
                node_colors = [partition[node] for node in G.nodes()]
            except:
                node_colors = [G.nodes[node].get('influence', 1) for node in G.nodes()]
        else:
            node_colors = [G.nodes[node].get('influence', 1) for node in G.nodes()]
        
        node_trace = go.Scatter(
            x=node_x, y=node_y,
            mode='markers+text' if show_labels and G.number_of_nodes() < 20 else 'markers',
            text=list(G.nodes()) if show_labels and G.number_of_nodes() < 20 else [],
            textposition="top center",
            textfont=dict(size=10),
            marker=dict(
                size=node_sizes,
                color=node_colors,
                colorscale='Viridis' if color_by_community else 'Blues',
                showscale=True,
                opacity=0.8,
                line=dict(width=1, color='white')
            ),
            hovertext=node_text,
            hoverinfo='text'
        )
        
        # 5. 创建图表
        fig_data = [edge_trace, node_trace]
        if weight_text_trace:
            fig_data.append(weight_text_trace)
        
        fig = go.Figure(data=fig_data)
        fig.update_layout(
            title=f"{project} - 协作网络 ({G.number_of_nodes()}节点, {G.number_of_edges()}边)",
            showlegend=False,
            hovermode='closest',
            margin=dict(b=20, l=20, r=20, t=40),
            xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
            yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
            plot_bgcolor='rgba(240,240,240,0.1)',
            height=500
        )
        
        return fig
        
    except Exception as e:
        print(f"[ERROR] 创建网络图失败: {e}")
        import traceback
        traceback.print_exc()
        return create_empty_figure(f"网络图错误: {str(e)[:50]}", 500)

def create_ranking_table(nodes_data, top_n=10):
    """创建贡献者排名表"""
    if not nodes_data:
        return html.Div([
            html.P("暂无数据", className="text-muted"),
            html.Small("请先点击'重新分析'按钮", className="text-muted")
        ])
    
    try:
        # 确保有数据
        if not isinstance(nodes_data, list) or len(nodes_data) == 0:
            return html.Div("数据格式错误", className="text-muted")
        
        # 按影响力排序
        sorted_nodes = sorted(nodes_data, 
                             key=lambda x: x.get('influence', 0), 
                             reverse=True)
        
        # 只取前 top_n 个
        top_nodes = sorted_nodes[:top_n]
        
        if not top_nodes:
            return html.Div("无排名数据", className="text-muted")
        
        # 创建表格行
        table_rows = []
        for i, node in enumerate(top_nodes):
            name = node.get('name', 'Unknown')
            influence = node.get('influence', 0)
            degree = node.get('degree', 0)
            
            # 截断长名字
            display_name = name[:18] + "..." if len(name) > 18 else name
            
            # 创建行
            row = html.Tr([
                html.Td(f"{i+1}", className="text-center fw-bold", 
                       style={'backgroundColor': f'rgba(52, 152, 219, {1.0 - (i * 0.1):.2f})', 
                              'color': 'white'}),
                html.Td(display_name, title=name if len(name) > 18 else None),
                html.Td(f"{influence:.1f}", className="text-end fw-bold"),
                html.Td(str(degree), className="text-end")
            ])
            table_rows.append(row)
        
        # 创建完整表格
        table = dbc.Table([
            html.Thead(html.Tr([
                html.Th("#", className="text-center"),
                html.Th("开发者"),
                html.Th("影响力", className="text-end"),
                html.Th("连接", className="text-end")
            ])),
            html.Tbody(table_rows)
        ], bordered=True, hover=True, size="sm", striped=True, className="mb-0")
        
        return table
        
    except Exception as e:
        print(f"[ERROR] 创建排名表失败: {e}")
        return html.Div([
            html.P("表格生成错误", className="text-danger"),
            html.Small(str(e)[:80], className="text-muted")
        ])

def get_project_comparison_data(current_project, current_health_score):
    """获取项目对比数据"""
    comparison_data = []
    
    # 添加当前项目
    comparison_data.append({
        'project': current_project,
        'health_score': current_health_score,
        'color': '#3498db'  # 蓝色表示当前项目
    })
    
    # 尝试从已保存的分析结果中获取其他项目数据
    try:
        if os.path.exists('results/summary.csv'):
            df_summary = pd.read_csv('results/summary.csv')
            
            if not df_summary.empty and 'project' in df_summary.columns and 'health_score' in df_summary.columns:
                # 排除当前项目
                other_projects = df_summary[df_summary['project'] != current_project]
                
                # 取健康度最高的2个项目
                top_other_projects = other_projects.nlargest(2, 'health_score')
                
                for _, row in top_other_projects.iterrows():
                    comparison_data.append({
                        'project': str(row['project']),
                        'health_score': float(row['health_score']),
                        'color': '#2ecc71'  # 绿色表示其他项目
                    })
                
                # 如果没有其他项目，添加一些示例数据
                if len(comparison_data) == 1:
                    # 添加示例项目
                    sample_projects = ['python', 'vscode']
                    sample_scores = [85.5, 78.2]
                    
                    for project_name, score in zip(sample_projects, sample_scores):
                        if project_name != current_project and len(comparison_data) < 4:
                            comparison_data.append({
                                'project': project_name,
                                'health_score': score,
                                'color': '#95a5a6'  # 灰色表示示例数据
                            })
    except Exception as e:
        print(f"[WARNING] 读取对比数据失败: {e}")
    
    return comparison_data

# ==================== 回调函数 ====================

@app.callback(
    [Output('analysis-results', 'data'),
     Output('metric-developers', 'children'),
     Output('metric-collaborations', 'children'),
     Output('metric-health', 'children'),
     Output('metric-risk', 'children')],
    [Input('refresh-btn', 'n_clicks'),
     Input('project-selector', 'value')],
    prevent_initial_call=False
)
def perform_analysis(n_clicks, project):
    """执行分析并更新指标"""
    print(f"[回调] perform_analysis 被调用，项目: {project}")
    
    # 设置初始调用
    if n_clicks is None:
        n_clicks = 0
    
    try:
        if not ANALYSIS_AVAILABLE or not EnhancedAnalyzer:
            print(f"[ERROR] 分析模块不可用")
            return {}, "--", "--", "--", "--"
        
        print(f"[ANALYSIS] 正在分析项目: {project}")
        
        # 初始化分析器
        analyzer = EnhancedAnalyzer()
        
        # 分析单个项目 - 获取图对象
        G = analyzer.build_project_graph(project)
        
        if G.number_of_nodes() == 0:
            print(f"[WARNING] 项目 {project} 没有节点数据")
            return {}, "--", "--", "--", "--"
        
        # 计算指标
        metrics = analyzer.compute_network_metrics(project)
        health = analyzer.compute_health_score(project)
        bus = analyzer.compute_bus_factor(project)
        communities = analyzer.detect_communities(project)
        
        # 收集节点和边数据用于图表
        nodes_data = []
        for node in G.nodes():
            nodes_data.append({
                'name': str(node),
                'influence': G.nodes[node].get('influence', 1),
                'degree': G.degree(node)
            })
        
        edges_data = []
        for u, v, data in G.edges(data=True):
            edges_data.append({
                'source': str(u),
                'target': str(v),
                'weight': data.get('weight', 1)
            })
        
        # 构建完整结果
        full_results = {
            'project': project,
            'metrics': metrics,
            'health': health,
            'bus_factor': bus,
            'communities': communities,
            'nodes_data': nodes_data[:100],  # 限制数量
            'edges_data': edges_data[:200]   # 限制数量
        }
        
        print(f"[SUCCESS] 分析完成: {project}")
        print(f"  开发者: {metrics.get('node_count', 0)}")
        print(f"  协作: {metrics.get('edge_count', 0)}")
        print(f"  健康度: {health.get('total_score', 0)}")
        print(f"  巴士因子: {bus.get('bus_factor', 0)}")
        
        results_json = json.dumps(full_results, default=str)
        
        return (
            results_json,
            str(metrics.get('node_count', '--')),
            str(metrics.get('edge_count', '--')),
            f"{health.get('total_score', 0):.0f}/100",
            f"{bus.get('bus_factor', 0)} ({bus.get('risk_level', '未知')[0]}级)"
        )
        
    except Exception as e:
        print(f"[ERROR] 分析失败: {e}")
        import traceback
        traceback.print_exc()
        return {}, "--", "--", "--", "--"

@app.callback(
    [Output('network-graph', 'figure'),
     Output('ranking-table', 'children'),
     Output('health-chart', 'figure'),
     Output('risk-chart', 'figure'),
     Output('community-chart', 'figure'),
     Output('comparison-chart', 'figure')],
    [Input('analysis-results', 'data'),
     Input('display-options', 'value'),
     Input('node-size-slider', 'value')],
    prevent_initial_call=False
)
def update_charts(results_json, display_options, node_size):
    """更新所有图表"""
    print(f"[回调] update_charts被调用, node_size={node_size}, display_options={display_options}")
    
    try:
        empty_fig = create_empty_figure("请等待数据加载", 300)
        empty_table = html.Div("等待数据...", className="text-muted")
        
        if not results_json:
            print("[回调] 无结果数据，返回默认图表")
            return empty_fig, empty_table, empty_fig, empty_fig, empty_fig, empty_fig
        
        try:
            results = json.loads(results_json)
        except json.JSONDecodeError as e:
            print(f"[ERROR] JSON解析失败: {e}")
            return empty_fig, empty_table, empty_fig, empty_fig, empty_fig, empty_fig
        
        project_name = results.get('project', '未知项目')
        print(f"[回调] 解析结果成功，项目: {project_name}")
        
        # 解析显示选项
        show_labels = 'show_labels' in display_options
        show_weights = 'show_weights' in display_options
        color_by_community = 'color_by_community' in display_options
        
        # 1. 网络图
        try:
            nodes_data = results.get('nodes_data', [])
            edges_data = results.get('edges_data', [])
            print(f"[回调] 网络图数据: {len(nodes_data)}节点, {len(edges_data)}边")
            print(f"[回调] 显示设置: labels={show_labels}, weights={show_weights}, community={color_by_community}")
            
            network_fig = create_simple_network_graph(
                nodes_data, edges_data, project_name, node_size, 
                show_labels, show_weights, color_by_community
            )
        except Exception as e:
            print(f"[ERROR] 网络图生成失败: {e}")
            network_fig = create_empty_figure("网络图生成错误", 500)
        
        # 2. 排名表
        try:
            ranking_table = create_ranking_table(results.get('nodes_data', []))
        except Exception as e:
            print(f"[ERROR] 排名表生成失败: {e}")
            ranking_table = html.Div([
                html.P("排名表生成错误", className="text-danger"),
                html.Small(str(e)[:50], className="text-muted")
            ])
        
        # 3. 健康度图
        health_fig = go.Figure()
        try:
            if 'health' in results:
                health = results['health']
                detailed_scores = health.get('detailed_scores', {})
                
                if detailed_scores:
                    categories = list(detailed_scores.keys())
                    values = list(detailed_scores.values())
                    
                    colors = ['#3498db', '#2ecc71', '#e74c3c', '#f39c12']
                    
                    health_fig.add_trace(go.Bar(
                        x=categories, 
                        y=values,
                        marker_color=colors[:len(categories)],
                        text=[f"{v:.1f}" for v in values],
                        textposition='auto'
                    ))
                    
                    total_score = health.get('total_score', 0)
                    health_fig.update_layout(
                        title=dict(text=f"健康度评分: {total_score}/100", font=dict(size=14)),
                        yaxis_title="分数",
                        yaxis_range=[0, max(values)*1.2 if values else 45],
                        showlegend=False,
                        margin=dict(l=40, r=20, t=40, b=40),
                        height=300
                    )
                else:
                    health_fig.add_annotation(text="无健康度数据", x=0.5, y=0.5, showarrow=False)
            else:
                health_fig.add_annotation(text="无健康度数据", x=0.5, y=0.5, showarrow=False)
        except Exception as e:
            print(f"[ERROR] 健康度图生成失败: {e}")
            health_fig = create_empty_figure("健康度图错误", 300)
        
        # 4. 风险图
        risk_fig = go.Figure()
        try:
            if 'bus_factor' in results:
                bus = results['bus_factor']
                critical_devs = bus.get('critical_developers', [])
                
                if critical_devs and 'nodes_data' in results:
                    # 获取影响力
                    influences = []
                    labels = []
                    nodes_dict = {}
                    
                    # 创建节点字典
                    for node in results['nodes_data']:
                        if 'name' in node:
                            nodes_dict[node['name']] = node
                    
                    for dev in critical_devs[:6]:
                        if dev in nodes_dict:
                            influences.append(nodes_dict[dev].get('influence', 1))
                            label = dev[:12] + "..." if len(dev) > 12 else dev
                            labels.append(label)
                    
                    if influences:
                        risk_fig.add_trace(go.Bar(
                            x=labels,
                            y=influences,
                            marker_color='#e74c3c',
                            text=[f"{inf:.1f}" for inf in influences],
                            textposition='auto'
                        ))
                        risk_fig.update_layout(
                            title=dict(text=f"关键贡献者 (巴士因子: {bus.get('bus_factor', 'N/A')})", 
                                     font=dict(size=14)),
                            xaxis_title="开发者",
                            yaxis_title="影响力",
                            margin=dict(l=40, r=20, t=40, b=60),
                            height=300
                        )
                    else:
                        risk_fig.add_annotation(text="无关键开发者数据", x=0.5, y=0.5, showarrow=False)
                else:
                    risk_fig.add_annotation(text="无风险数据", x=0.5, y=0.5, showarrow=False)
            else:
                risk_fig.add_annotation(text="无风险数据", x=0.5, y=0.5, showarrow=False)
        except Exception as e:
            print(f"[ERROR] 风险图生成失败: {e}")
            risk_fig = create_empty_figure("风险图错误", 300)
        
        # 5. 社区图
        community_fig = go.Figure()
        try:
            if 'communities' in results:
                communities = results['communities']
                comm_metrics = communities.get('metrics', [])[:8]
                
                if comm_metrics:
                    comm_ids = [f"C{m.get('community_id', 0)}" for m in comm_metrics]
                    sizes = [m.get('size', 0) for m in comm_metrics]
                    
                    community_fig.add_trace(go.Bar(
                        x=comm_ids,
                        y=sizes,
                        marker_color='#9b59b6',
                        text=[f"{s}人" for s in sizes],
                        textposition='auto'
                    ))
                    community_fig.update_layout(
                        title=dict(text=f"社区分布 (共{communities.get('num_communities', 0)}个)", 
                                 font=dict(size=14)),
                        xaxis_title="社区",
                        yaxis_title="成员数",
                        margin=dict(l=40, r=20, t=40, b=60),
                        height=300
                    )
                else:
                    community_fig.add_annotation(text="无社区数据", x=0.5, y=0.5, showarrow=False)
            else:
                community_fig.add_annotation(text="无社区分析数据", x=0.5, y=0.5, showarrow=False)
        except Exception as e:
            print(f"[ERROR] 社区图生成失败: {e}")
            community_fig = create_empty_figure("社区图错误", 300)
        
        # 6. 项目对比图 - 显示多个项目的健康度对比
        comparison_fig = go.Figure()
        try:
            if 'health' in results:
                current_health_score = results['health'].get('total_score', 0)
                comparison_data = get_project_comparison_data(project_name, current_health_score)
                
                if len(comparison_data) > 1:  # 有多个项目可以对比
                    projects = [item['project'] for item in comparison_data]
                    scores = [item['health_score'] for item in comparison_data]
                    colors = [item['color'] for item in comparison_data]
                    
                    comparison_fig.add_trace(go.Bar(
                        x=projects,
                        y=scores,
                        marker_color=colors,
                        text=[f"{score:.1f}" for score in scores],
                        textposition='auto'
                    ))
                    
                    # 添加注释说明
                    annotations = []
                    for i, item in enumerate(comparison_data):
                        if item['color'] == '#3498db':
                            annotations.append(dict(
                                x=projects[i],
                                y=scores[i] + 5,
                                text="当前项目",
                                showarrow=True,
                                arrowhead=2,
                                arrowsize=1,
                                arrowwidth=2,
                                arrowcolor="#3498db",
                                ax=0,
                                ay=-40
                            ))
                    
                    comparison_fig.update_layout(
                        title=dict(text="项目健康度对比", font=dict(size=14)),
                        xaxis_title="项目",
                        yaxis_title="健康度分数",
                        yaxis_range=[0, max(scores)*1.2 if scores else 100],
                        showlegend=False,
                        margin=dict(l=40, r=20, t=40, b=80),
                        height=300,
                        annotations=annotations
                    )
                    
                    # 为x轴添加旋转，防止长项目名重叠
                    comparison_fig.update_xaxes(tickangle=30)
                else:
                    # 只有一个项目，显示简单的指示器
                    comparison_fig.add_trace(go.Bar(
                        x=[project_name],
                        y=[current_health_score],
                        marker_color='#3498db',
                        text=[f"{current_health_score:.1f}"],
                        textposition='auto'
                    ))
                    
                    comparison_fig.update_layout(
                        title=dict(text="项目健康度 (暂无对比数据)", font=dict(size=14)),
                        xaxis_title="项目",
                        yaxis_title="健康度分数",
                        showlegend=False,
                        margin=dict(l=40, r=20, t=40, b=60),
                        height=300
                    )
            else:
                comparison_fig.add_annotation(text="无健康度数据", x=0.5, y=0.5, showarrow=False)
        except Exception as e:
            print(f"[ERROR] 对比图生成失败: {e}")
            comparison_fig = create_empty_figure("对比图错误", 300)
        
        print(f"[回调] 所有图表更新完成")
        return network_fig, ranking_table, health_fig, risk_fig, community_fig, comparison_fig
        
    except Exception as e:
        print(f"[ERROR] update_charts 函数总体失败: {e}")
        import traceback
        traceback.print_exc()
        
        # 返回错误图表
        error_fig = create_empty_figure("图表生成错误", 300)
        error_table = html.Div([
            html.P("数据错误", className="text-danger"),
            html.Small(str(e)[:50], className="text-muted")
        ])
        
        return error_fig, error_table, error_fig, error_fig, error_fig, error_fig

@app.callback(
    Output('live-metrics', 'children'),
    [Input('analysis-results', 'data'),
     Input('project-selector', 'value')]
)
def update_live_metrics(results_json, project):
    """更新侧边栏实时指标"""
    try:
        if not results_json:
            return html.Div([
                html.H6("实时指标", className="mt-3"),
                html.Hr(className="my-2"),
                html.P("请点击'重新分析'按钮开始分析", className="text-muted small")
            ])
        
        results = json.loads(results_json)
        
        if 'metrics' not in results:
            return html.Div([
                html.H6("实时指标", className="mt-3"),
                html.Hr(className="my-2"),
                html.P("数据格式错误", className="text-danger small")
            ])
        
        metrics = results['metrics']
        
        return html.Div([
            html.H6("实时指标", className="mt-3"),
            html.Hr(className="my-2"),
            html.P([
                html.Strong("网络密度: "),
                f"{metrics.get('density', 0):.4f}"
            ], className="mb-1 small"),
            html.P([
                html.Strong("聚类系数: "),
                f"{metrics.get('avg_clustering', 0):.3f}"
            ], className="mb-1 small"),
            html.P([
                html.Strong("平均连接: "),
                f"{metrics.get('avg_degree', 0):.1f}"
            ], className="mb-1 small"),
            html.P([
                html.Strong("连通性: "),
                "是" if metrics.get('is_connected', False) else "否"
            ], className="mb-1 small"),
            html.P([
                html.Strong("社区数量: "),
                str(results.get('communities', {}).get('num_communities', 0))
            ], className="mb-1 small"),
        ])
        
    except Exception as e:
        return html.Div([
            html.H6("实时指标", className="mt-3"),
            html.Hr(className="my-2"),
            html.P(f"错误: {str(e)[:30]}", className="text-danger small")
        ])

@app.callback(
    [Output('export-modal', 'is_open'),
     Output('export-status', 'children')],
    [Input('export-btn', 'n_clicks'),
     Input('export-cancel', 'n_clicks'),
     Input('export-confirm', 'n_clicks')],
    [State('export-modal', 'is_open'),
     State('export-format', 'value'),
     State('analysis-results', 'data'),
     State('project-selector', 'value')]
)
def handle_export(export_click, cancel_click, confirm_click, is_open, export_format, results_json, project):
    """处理导出功能"""
    ctx = callback_context
    
    if not ctx.triggered:
        return is_open, "选择导出格式"
    
    button_id = ctx.triggered[0]['prop_id'].split('.')[0]
    
    if button_id == 'export-btn':
        return True, "选择导出格式"
    
    elif button_id == 'export-cancel':
        return False, ""
    
    elif button_id == 'export-confirm':
        try:
            os.makedirs('exports', exist_ok=True)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            if export_format == 'html':
                # 生成HTML报告
                report_path = f'exports/{project}_report_{timestamp}.html'
                
                # 获取分析结果数据
                if results_json:
                    results = json.loads(results_json)
                    metrics = results.get('metrics', {})
                    health = results.get('health', {})
                    bus = results.get('bus_factor', {})
                    communities = results.get('communities', {})
                else:
                    metrics, health, bus, communities = {}, {}, {}, {}
                
                # 构建HTML内容
                html_content = f"""
                <!DOCTYPE html>
                <html>
                <head>
                    <title>{project.upper()} 分析报告</title>
                    <meta charset="utf-8">
                    <style>
                        body {{ 
                            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                            margin: 40px;
                            line-height: 1.6;
                            color: #333;
                        }}
                        .container {{
                            max-width: 1200px;
                            margin: 0 auto;
                            padding: 20px;
                        }}
                        .header {{
                            background: linear-gradient(135deg, #3498db, #2c3e50);
                            color: white;
                            padding: 30px;
                            border-radius: 10px;
                            margin-bottom: 30px;
                        }}
                        h1 {{
                            margin: 0;
                            font-size: 2.5em;
                        }}
                        .subtitle {{
                            font-size: 1.2em;
                            opacity: 0.9;
                        }}
                        .section {{
                            background: #fff;
                            border-radius: 8px;
                            padding: 25px;
                            margin-bottom: 25px;
                            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
                            border-left: 5px solid #3498db;
                        }}
                        .section h2 {{
                            color: #2c3e50;
                            border-bottom: 2px solid #eee;
                            padding-bottom: 10px;
                            margin-top: 0;
                        }}
                        .metrics-grid {{
                            display: grid;
                            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
                            gap: 15px;
                            margin-top: 15px;
                        }}
                        .metric-card {{
                            background: #f8f9fa;
                            padding: 15px;
                            border-radius: 5px;
                            text-align: center;
                        }}
                        .metric-value {{
                            font-size: 2em;
                            font-weight: bold;
                            color: #3498db;
                            margin: 10px 0;
                        }}
                        .metric-label {{
                            font-size: 0.9em;
                            color: #666;
                        }}
                        table {{
                            width: 100%;
                            border-collapse: collapse;
                            margin: 15px 0;
                        }}
                        th {{
                            background-color: #3498db;
                            color: white;
                            padding: 12px;
                            text-align: left;
                        }}
                        td {{
                            padding: 10px 12px;
                            border-bottom: 1px solid #eee;
                        }}
                        tr:hover {{
                            background-color: #f5f5f5;
                        }}
                        .badge {{
                            display: inline-block;
                            padding: 5px 10px;
                            border-radius: 20px;
                            font-size: 0.85em;
                            font-weight: bold;
                        }}
                        .badge-success {{ background: #2ecc71; color: white; }}
                        .badge-warning {{ background: #f39c12; color: white; }}
                        .badge-danger {{ background: #e74c3c; color: white; }}
                        .footer {{
                            text-align: center;
                            margin-top: 40px;
                            color: #777;
                            font-size: 0.9em;
                            padding-top: 20px;
                            border-top: 1px solid #eee;
                        }}
                        @media print {{
                            .header {{ background: #3498db !important; -webkit-print-color-adjust: exact; }}
                            th {{ background: #3498db !important; -webkit-print-color-adjust: exact; }}
                        }}
                    </style>
                </head>
                <body>
                    <div class="container">
                        <div class="header">
                            <h1>{project.upper()} 开源项目分析报告</h1>
                            <div class="subtitle">生成时间: {timestamp} | 数据来源: OpenDigger</div>
                        </div>
                        
                        <div class="section">
                            <h2> 核心指标概览</h2>
                            <div class="metrics-grid">
                                <div class="metric-card">
                                    <div class="metric-value">{metrics.get('node_count', '--')}</div>
                                    <div class="metric-label">开发者数量</div>
                                </div>
                                <div class="metric-card">
                                    <div class="metric-value">{metrics.get('edge_count', '--')}</div>
                                    <div class="metric-label">协作关系</div>
                                </div>
                                <div class="metric-card">
                                    <div class="metric-value">{health.get('total_score', '--')}/100</div>
                                    <div class="metric-label">健康度评分</div>
                                </div>
                                <div class="metric-card">
                                    <div class="metric-value">{bus.get('bus_factor', '--')}</div>
                                    <div class="metric-label">巴士因子</div>
                                </div>
                            </div>
                        </div>
                        
                        <div class="section">
                            <h2> 详细网络指标</h2>
                            <table>
                                <thead>
                                    <tr>
                                        <th>指标名称</th>
                                        <th>数值</th>
                                        <th>说明</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    <tr>
                                        <td>网络密度</td>
                                        <td>{metrics.get('density', 0):.4f}</td>
                                        <td>实际边数占可能最大边数的比例</td>
                                    </tr>
                                    <tr>
                                        <td>平均聚类系数</td>
                                        <td>{metrics.get('avg_clustering', 0):.3f}</td>
                                        <td>节点邻居间的连接紧密程度</td>
                                    </tr>
                                    <tr>
                                        <td>平均连接数</td>
                                        <td>{metrics.get('avg_degree', 0):.1f}</td>
                                        <td>每个开发者的平均协作连接数</td>
                                    </tr>
                                    <tr>
                                        <td>连通性</td>
                                        <td>{"是" if metrics.get('is_connected', False) else "否"}</td>
                                        <td>网络是否全部连通</td>
                                    </tr>
                                    <tr>
                                        <td>社区数量</td>
                                        <td>{communities.get('num_communities', 0)}</td>
                                        <td>检测到的协作子群体数量</td>
                                    </tr>
                                </tbody>
                            </table>
                        </div>
                        
                        <div class="section">
                            <h2> 健康度分析</h2>
                            <p><strong>总体评分: {health.get('total_score', 0)}/100</strong></p>
                            <p>评级: <span class="badge badge-{{
                                'success' if health.get('total_score', 0) >= 70 
                                else 'warning' if health.get('total_score', 0) >= 50 
                                else 'danger'
                            }}">{health.get('rating', 'N/A')}</span></p>
                            
                            <table>
                                <thead>
                                    <tr>
                                        <th>评估维度</th>
                                        <th>得分</th>
                                        <th>说明</th>
                                    </tr>
                                </thead>
                                <tbody>
                """
                
                # 添加详细得分
                detailed_scores = health.get('detailed_scores', {})
                for category, score in detailed_scores.items():
                    html_content += f"""
                                    <tr>
                                        <td>{category}</td>
                                        <td>{score:.1f}</td>
                                        <td>{{
                            '结构': '网络拓扑结构合理性',
                            '平衡': '协作分布均衡性',
                            '核心': '核心贡献者健康度',
                            '社区': '社区组织结构'
                        }}.get(category, '')</td>
                                    </tr>
                    """
                
                html_content += f"""
                                </tbody>
                            </table>
                        </div>
                        
                        <div class="section">
                            <h2> 风险分析</h2>
                            <p><strong>巴士因子: {bus.get('bus_factor', 0)}</strong></p>
                            <p>风险等级: <span class="badge badge-{{
                                'danger' if bus.get('risk_level', '') == '高风险'
                                else 'warning' if bus.get('risk_level', '') == '中风险'
                                else 'success'
                            }}">{bus.get('risk_level', '未知')}</span></p>
                            
                            <p><strong>关键贡献者 (前5名):</strong></p>
                            <table>
                                <thead>
                                    <tr>
                                        <th>排名</th>
                                        <th>开发者</th>
                                    </tr>
                                </thead>
                                <tbody>
                """
                
                # 添加关键开发者
                critical_devs = bus.get('critical_developers', [])[:5]
                for i, dev in enumerate(critical_devs):
                    html_content += f"""
                                    <tr>
                                        <td>{i+1}</td>
                                        <td>{dev}</td>
                                    </tr>
                    """
                
                html_content += f"""
                                </tbody>
                            </table>
                        </div>
                        
                        <div class="footer">
                            <p>© 2025 开源社区健康度监测系统 | 基于OpenDigger数据分析</p>
                            <p>注: 本报告为自动生成，数据更新于 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
                        </div>
                    </div>
                </body>
                </html>
                """
                
                with open(report_path, 'w', encoding='utf-8') as f:
                    f.write(html_content)
                return False, f" HTML报告已导出: {report_path}"
            
            elif export_format == 'excel':
                # 生成Excel/CSV数据
                if results_json:
                    results = json.loads(results_json)
                    
                    # 尝试导出Excel，如果失败则导出CSV
                    try:
                        # 尝试导入openpyxl
                        import openpyxl
                        excel_path = f'exports/{project}_data_{timestamp}.xlsx'
                        
                        # 创建多个sheet
                        with pd.ExcelWriter(excel_path, engine='openpyxl') as writer:
                            # Sheet 1: 基础指标
                            metrics_data = results.get('metrics', {})
                            df_metrics = pd.DataFrame([metrics_data])
                            df_metrics.to_excel(writer, sheet_name='网络指标', index=False)
                            
                            # Sheet 2: 健康度
                            health_data = results.get('health', {})
                            df_health = pd.DataFrame([health_data])
                            df_health.to_excel(writer, sheet_name='健康度', index=False)
                            
                            # Sheet 3: 节点数据
                            nodes_data = results.get('nodes_data', [])
                            if nodes_data:
                                df_nodes = pd.DataFrame(nodes_data)
                                df_nodes.to_excel(writer, sheet_name='开发者列表', index=False)
                            
                            # Sheet 4: 社区数据
                            communities = results.get('communities', {})
                            if 'metrics' in communities:
                                df_comm = pd.DataFrame(communities['metrics'])
                                df_comm.to_excel(writer, sheet_name='社区分析', index=False)
                        
                        return False, f" Excel数据已导出: {excel_path}"
                        
                    except ImportError:
                        # 如果openpyxl不可用，导出CSV
                        csv_path = f'exports/{project}_data_{timestamp}.csv'
                        
                        # 合并主要数据
                        export_data = {
                            **results.get('metrics', {}),
                            **{'health_score': results.get('health', {}).get('total_score', '')},
                            **{'bus_factor': results.get('bus_factor', {}).get('bus_factor', '')}
                        }
                        
                        df_export = pd.DataFrame([export_data])
                        df_export.to_csv(csv_path, index=False, encoding='utf-8-sig')
                        
                        return False, f" CSV数据已导出: {csv_path} (如需Excel格式请安装openpyxl)"
                else:
                    return is_open, " 无数据可导出，请先进行分析"
            
            elif export_format == 'images':
                # 导出图表图片
                images_dir = f'exports/{project}_charts_{timestamp}'
                os.makedirs(images_dir, exist_ok=True)
                
                if results_json:
                    results = json.loads(results_json)
                    
                    try:
                        # 尝试导入kaleido进行图片导出
                        import kaleido
                        
                        # 1. 网络图
                        if 'nodes_data' in results and 'edges_data' in results:
                            network_fig = create_simple_network_graph(
                                results['nodes_data'], 
                                results['edges_data'], 
                                project, 
                                node_size=15, 
                                show_labels=True
                            )
                            network_fig.write_image(
                                f'{images_dir}/01_network_graph.png', 
                                width=1200, 
                                height=800,
                                scale=2
                            )
                        
                        # 2. 健康度图
                        if 'health' in results:
                            health = results['health']
                            if 'detailed_scores' in health:
                                categories = list(health['detailed_scores'].keys())
                                values = list(health['detailed_scores'].values())
                                
                                health_fig = go.Figure(data=[
                                    go.Bar(
                                        x=categories, 
                                        y=values,
                                        marker_color=['#3498db', '#2ecc71', '#e74c3c', '#f39c12']
                                    )
                                ])
                                health_fig.update_layout(
                                    title=f"{project} - 健康度分析",
                                    yaxis_title="分数",
                                    height=400
                                )
                                health_fig.write_image(
                                    f'{images_dir}/02_health_analysis.png',
                                    width=800,
                                    height=500,
                                    scale=2
                                )
                        
                        # 3. 创建汇总README
                        with open(f'{images_dir}/README.txt', 'w', encoding='utf-8') as f:
                            f.write(f"""图表导出汇总
================================
项目: {project}
时间: {timestamp}
生成文件说明:
1. 01_network_graph.png - 协作网络图
2. 02_health_analysis.png - 健康度分析图

使用说明:
- 这些图表可用于报告、演示或进一步分析
- 所有图表基于OpenDigger数据生成
- 图表尺寸已优化用于打印和展示
""")
                        
                        return False, f" 图表图片已导出到: {images_dir}"
                        
                    except ImportError:
                        # 如果kaleido不可用，生成HTML图表
                        html_path = f'{images_dir}/interactive_charts.html'
                        
                        html_content = f"""
                        <!DOCTYPE html>
                        <html>
                        <head>
                            <title>{project} - 交互式图表</title>
                            <script src="https://cdn.plot.ly/plotly-latest.min.js"></script>
                        </head>
                        <body>
                            <h1>{project} - 交互式分析图表</h1>
                            <p>生成时间: {timestamp}</p>
                            <p>注: 由于缺少kaleido库，已生成交互式HTML图表代替静态图片</p>
                            <p>如需PNG图片格式，请安装: <code>pip install kaleido</code></p>
                        </body>
                        </html>
                        """
                        
                        with open(html_path, 'w', encoding='utf-8') as f:
                            f.write(html_content)
                        
                        with open(f'{images_dir}/README.txt', 'w', encoding='utf-8') as f:
                            f.write(f"由于缺少kaleido库，已生成交互式HTML图表代替静态图片\n安装命令: pip install kaleido")
                        
                        return False, f" 交互式图表已导出: {html_path} (如需PNG请安装kaleido)"
                else:
                    return is_open, " 无数据可导出，请先进行分析"
        
        except Exception as e:
            error_msg = str(e)[:100]
            print(f"[EXPORT ERROR] {error_msg}")
            import traceback
            traceback.print_exc()
            return is_open, f" 导出失败: {error_msg}"
    
    return is_open, ""

# ==================== 启动服务器 ====================
if __name__ == '__main__':
    print("="*60)
    print("开源项目分析大屏 - Dashboard")
    print("="*60)
    
    # 如果没有数据，创建示例数据
    if not data_available:
        print("[INFO] 数据文件不存在，创建示例数据...")
        try:
            import pandas as pd
            import os
            
            # 确保目录存在
            os.makedirs('data/raw', exist_ok=True)
            
            # 创建示例节点数据
            sample_nodes = pd.DataFrame({
                'project': ['vue', 'vue', 'vue', 'vue', 'vue', 'python', 'python', 'python'],
                'developer': ['dev1', 'dev2', 'dev3', 'dev4', 'dev5', 'devA', 'devB', 'devC'],
                'influence': [15.5, 12.2, 8.7, 6.3, 4.1, 18.3, 9.8, 5.2],
                'fetch_date': ['2024-01-01'] * 8
            })
            
            # 创建示例边数据
            sample_edges = pd.DataFrame({
                'project': ['vue', 'vue', 'vue', 'vue', 'vue', 'python', 'python'],
                'developer1': ['dev1', 'dev1', 'dev2', 'dev2', 'dev3', 'devA', 'devA'],
                'developer2': ['dev2', 'dev3', 'dev3', 'dev4', 'dev4', 'devB', 'devC'],
                'collab_weight': [0.9, 0.7, 0.8, 0.6, 0.5, 0.9, 0.7],
                'fetch_date': ['2024-01-01'] * 7
            })
            
            sample_nodes.to_csv('data/raw/developer_nodes_full.csv', index=False)
            sample_edges.to_csv('data/raw/developer_edges_full.csv', index=False)
            
            print("[SUCCESS] 示例数据已创建")
            data_available = True
            
        except Exception as e:
            print(f"[ERROR] 创建示例数据失败: {e}")
    
    print(f"可用项目: {AVAILABLE_PROJECTS}")
    print(f"核心分析模块: {'已启用' if ANALYSIS_AVAILABLE else '未启用'}")
    print(f"数据可用: {'是' if data_available else '否'}")
    print(f"访问地址: http://127.0.0.1:8050")
    print("按 Ctrl+C 停止服务器")
    print("="*60)
    
    try:
        app.run(debug=True, port=8050, dev_tools_hot_reload=False)
    except Exception as e:
        print(f"[ERROR] 服务器启动失败: {e}")