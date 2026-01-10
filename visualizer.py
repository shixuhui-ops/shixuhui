from datetime import datetime
import plotly.graph_objects as go
import plotly.express as px
import matplotlib.pyplot as plt
import networkx as nx
import pandas as pd
import numpy as np
from plotly.subplots import make_subplots
import plotly.io as pio
import os
import json
import warnings
import re
warnings.filterwarnings('ignore')

class EnhancedVisualizer:
    def __init__(self, analyzer=None):
        self.analyzer = analyzer
        if analyzer:
            self.results = analyzer.results
            self.graphs = analyzer.graphs
        else:
            self.results = {}
            self.graphs = {}
        
    def set_analyzer(self, analyzer):
        self.analyzer = analyzer
        self.results = analyzer.results if analyzer else {}
        self.graphs = analyzer.graphs if analyzer else {}
    
    def _sanitize_text(self, text: str, max_length: int = 100) -> str:
        if not isinstance(text, str):
            text = str(text)
        text = re.sub(r'[<>"\';&|`$]', '', text)
        if len(text) > max_length:
            text = text[:max_length]
        return text
    
    def get_available_projects(self):
        if self.analyzer:
            return self.analyzer.get_available_projects()[:20]  # 限制返回数量
        elif self.results:
            return list(self.results.keys())[:20]
        else:
            return []
    
    def plot_3d_network(self, project='vue', show_labels=True, max_nodes=50):
        project = self._sanitize_text(project, 50)
        
        if not self.analyzer or project not in self.graphs:
            return self._create_empty_plot(f"项目 '{project}' 无数据")
        
        G = self.graphs[project]
        
        if G.number_of_nodes() == 0:
            return self._create_empty_plot(f"项目 '{project}' 无节点数据")
        
        if G.number_of_nodes() > max_nodes:
            nodes_to_show = list(G.nodes())[:max_nodes]
            G = G.subgraph(nodes_to_show)
        
        try:
            pos = nx.spring_layout(G, dim=3, seed=42)
        except:
            return self._create_empty_plot("3D布局生成失败")
        
        node_x, node_y, node_z = [], [], []
        for node in G.nodes():
            if node in pos:
                x, y, z = pos[node]
                node_x.append(float(x))
                node_y.append(float(y))
                node_z.append(float(z))
        
        edge_x, edge_y, edge_z = [], [], []
        edges_to_show = min(100, len(G.edges()))
        for edge in list(G.edges())[:edges_to_show]:
            if edge[0] in pos and edge[1] in pos:
                x0, y0, z0 = pos[edge[0]]
                x1, y1, z1 = pos[edge[1]]
                edge_x.extend([float(x0), float(x1), None])
                edge_y.extend([float(y0), float(y1), None])
                edge_z.extend([float(z0), float(z1), None])
        
        node_sizes = []
        for n in G.nodes():
            influence = G.nodes[n].get('influence', 1)
            influence = max(1, min(float(influence), 100))
            node_sizes.append(max(5, min(20, influence * 2)))
        
        node_colors = []
        if project in self.results and 'communities' in self.results[project]:
            partition = self.results[project]['communities'].get('partition', {})
            for n in G.nodes():
                node_colors.append(int(partition.get(str(n), 0)) % 10)
        else:
            node_colors = [0] * len(G.nodes())
        
        edge_trace = go.Scatter3d(
            x=edge_x, y=edge_y, z=edge_z,
            mode='lines',
            line=dict(width=1, color='rgba(150,150,150,0.4)'),
            hoverinfo='none',
            showlegend=False
        )
        
        node_labels = []
        for n in G.nodes():
            label = self._sanitize_text(n, 30)
            influence = G.nodes[n].get('influence', 1)
            influence = max(0, min(float(influence), 1000))
            node_labels.append(f"{label}<br>影响力: {influence:.1f}")
        
        node_trace = go.Scatter3d(
            x=node_x, y=node_y, z=node_z,
            mode='markers+text' if show_labels and len(G.nodes()) < 30 else 'markers',
            text=node_labels if show_labels and len(G.nodes()) < 30 else [],
            textposition="top center",
            marker=dict(
                size=node_sizes,
                color=node_colors,
                colorscale='Viridis',
                showscale=True,
                colorbar=dict(title='社区ID', x=1.1),
                line=dict(width=1, color='white')
            ),
            hovertemplate='<b>%{text}</b><extra></extra>',
            showlegend=False
        )
        
        safe_project = self._sanitize_text(project.upper(), 50)
        fig = go.Figure(data=[edge_trace, node_trace])
        fig.update_layout(
            title=f'{safe_project} - 3D协作网络',
            scene=dict(
                xaxis=dict(showbackground=False, showticklabels=False, title=''),
                yaxis=dict(showbackground=False, showticklabels=False, title=''),
                zaxis=dict(showbackground=False, showticklabels=False, title='')
            ),
            showlegend=False,
            height=600,
            margin=dict(l=0, r=0, b=0, t=40)
        )
        
        return fig
    
    def plot_network_2d(self, project='vue', show_labels=True, layout='spring'):
        project = self._sanitize_text(project, 50)
        
        if not self.analyzer or project not in self.graphs:
            return self._create_empty_plot(f"项目 '{project}' 无数据")
        
        G = self.graphs[project]
        
        if G.number_of_nodes() == 0:
            return self._create_empty_plot(f"项目 '{project}' 无节点数据")
        
        try:
            if layout == 'spring':
                pos = nx.spring_layout(G, seed=42, k=1.5)
            elif layout == 'circular':
                pos = nx.circular_layout(G)
            elif layout == 'kamada_kawai':
                pos = nx.kamada_kawai_layout(G)
            else:
                pos = nx.spring_layout(G, seed=42)
        except:
            return self._create_empty_plot("布局生成失败")
        
        edge_x, edge_y = [], []
        edge_weights = []
        
        edges_to_show = min(150, len(G.edges()))
        for edge in list(G.edges(data=True))[:edges_to_show]:
            u, v, data = edge
            if u in pos and v in pos:
                x0, y0 = pos[u]
                x1, y1 = pos[v]
                edge_x.extend([float(x0), float(x1), None])
                edge_y.extend([float(y0), float(y1), None])
                weight = data.get('weight', 1)
                weight = max(0.0, min(float(weight), 1.0))
                edge_weights.append(weight)
        
        edge_trace = go.Scatter(
            x=edge_x, y=edge_y,
            mode='lines',
            line=dict(width=0.8, color='rgba(120,120,120,0.3)'),
            hoverinfo='none',
            showlegend=False
        )
        
        node_x, node_y = [], []
        node_text = []
        node_sizes = []
        
        for node in G.nodes():
            if node in pos:
                x, y = pos[node]
                node_x.append(float(x))
                node_y.append(float(y))
                influence = G.nodes[node].get('influence', 1)
                influence = max(0, min(float(influence), 1000))
                degree = G.degree(node)
                safe_node = self._sanitize_text(node, 30)
                node_text.append(f"{safe_node}<br>影响力: {influence:.1f}<br>连接数: {degree}")
                node_sizes.append(max(8, min(25, influence * 1.5)))
        
        node_colors = []
        if project in self.results and 'communities' in self.results[project]:
            partition = self.results[project]['communities'].get('partition', {})
            for n in G.nodes():
                node_colors.append(int(partition.get(str(n), 0)) % 10)
        else:
            node_colors = [0] * len(G.nodes())
        
        node_labels = []
        for n in G.nodes():
            node_labels.append(self._sanitize_text(n, 20))
        
        node_trace = go.Scatter(
            x=node_x, y=node_y,
            mode='markers+text' if show_labels and len(G.nodes()) < 40 else 'markers',
            text=node_labels if show_labels and len(G.nodes()) < 40 else [],
            textposition="top center",
            marker=dict(
                size=node_sizes,
                color=node_colors,
                colorscale='Viridis',
                showscale=len(set(node_colors)) > 1,
                colorbar=dict(title='社区', x=1.1),
                opacity=0.9,
                line=dict(width=1.5, color='white')
            ),
            hovertext=node_text,
            hoverinfo='text',
            showlegend=False
        )
        
        safe_project = self._sanitize_text(project.upper(), 50)
        fig = go.Figure(data=[edge_trace, node_trace])
        fig.update_layout(
            title=f'{safe_project} - 协作网络图 (共{G.number_of_nodes()}节点, {G.number_of_edges()}边)',
            showlegend=False,
            hovermode='closest',
            margin=dict(b=20, l=20, r=100, t=40),
            xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
            yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
            plot_bgcolor='rgba(245,245,245,0.8)',
            height=500
        )
        
        return fig
    
    def plot_timeline(self, project='vue'):
        project = self._sanitize_text(project, 50)
        
        try:
            if not self.analyzer or project not in self.results:
                return self._create_empty_plot("无项目数据")
            
            if 'temporal' not in self.results[project]:
                return self._create_empty_plot("无时序数据")
            
            temporal_data = self.results[project]['temporal']
            
            if 'error' in temporal_data or not temporal_data.get('temporal_data'):
                return self._create_empty_plot("无足够时序数据")
            
            df = pd.DataFrame(temporal_data['temporal_data'])
            
            if len(df) < 2:
                return self._create_empty_plot("时序数据不足")
            
            df['developers'] = pd.to_numeric(df['developers'], errors='coerce').fillna(0).astype(int)
            df['collaborations'] = pd.to_numeric(df['collaborations'], errors='coerce').fillna(0).astype(int)
            df['density'] = pd.to_numeric(df['density'], errors='coerce').fillna(0)
            
            df['developers'] = df['developers'].clip(0, 10000)
            df['collaborations'] = df['collaborations'].clip(0, 50000)
            df['density'] = df['density'].clip(0, 1)
            
            safe_months = [self._sanitize_text(str(m), 10) for m in df['month']]
            
            fig = make_subplots(
                rows=2, cols=2,
                subplot_titles=('开发者数量变化', '协作关系变化', 
                              '网络密度变化', '社区增长趋势'),
                vertical_spacing=0.15,
                horizontal_spacing=0.15
            )
            
            fig.add_trace(
                go.Scatter(x=safe_months, y=df['developers'], 
                          mode='lines+markers', name='开发者数',
                          line=dict(color='#3498db', width=3),
                          marker=dict(size=8)),
                row=1, col=1
            )
            
            fig.add_trace(
                go.Scatter(x=safe_months, y=df['collaborations'],
                          mode='lines+markers', name='协作关系',
                          line=dict(color='#e74c3c', width=3),
                          marker=dict(size=8)),
                row=1, col=2
            )
            
            fig.add_trace(
                go.Scatter(x=safe_months, y=df['density'],
                          mode='lines+markers', name='网络密度',
                          line=dict(color='#2ecc71', width=3),
                          marker=dict(size=8)),
                row=2, col=1
            )
            
            safe_project = self._sanitize_text(project.upper(), 50)
            fig.update_layout(
                title=f'{safe_project} - 时间演化分析',
                height=600,
                showlegend=True,
                legend=dict(x=1.02, y=1)
            )
            
            return fig
            
        except Exception as e:
            return self._create_empty_plot(f"时序图生成失败: {str(e)[:50]}")
    
    def plot_community_heatmap(self, project='vue'):
        project = self._sanitize_text(project, 50)
        
        try:
            if not self.analyzer or project not in self.results:
                return self._create_empty_plot("无项目数据")
            
            if 'communities' not in self.results[project]:
                return self._create_empty_plot("无社区数据")
            
            communities = self.results[project]['communities']
            metrics = communities.get('metrics', [])
            
            if not metrics:
                return self._create_empty_plot("无社区分析数据")
            
            comm_ids = []
            sizes = []
            densities = []
            avg_influence = []
            
            for metric in metrics[:12]:
                comm_id = metric.get('community_id', 0)
                size = metric.get('size', 0)
                density = metric.get('density', 0)
                influence = metric.get('avg_influence', 0)
                
                size = max(0, min(int(size), 1000))
                density = max(0.0, min(float(density), 1.0))
                influence = max(0.0, min(float(influence), 1000.0))
                
                comm_ids.append(f"社区{comm_id}")
                sizes.append(size)
                densities.append(density)
                avg_influence.append(influence)
            
            fig = make_subplots(
                rows=1, cols=3,
                subplot_titles=(f'社区大小 (共{len(metrics)}个)', '社区密度', '平均影响力'),
                horizontal_spacing=0.12
            )
            
            fig.add_trace(
                go.Bar(x=comm_ids, y=sizes, name='大小', 
                       marker_color='#3498db',
                       text=sizes,
                       textposition='auto'),
                row=1, col=1
            )
            
            fig.add_trace(
                go.Bar(x=comm_ids, y=densities, name='密度',
                       marker_color='#e74c3c',
                       text=[f"{d:.3f}" for d in densities],
                       textposition='auto'),
                row=1, col=2
            )
            
            fig.add_trace(
                go.Bar(x=comm_ids, y=avg_influence, name='平均影响力',
                       marker_color='#2ecc71',
                       text=[f"{i:.1f}" for i in avg_influence],
                       textposition='auto'),
                row=1, col=3
            )
            
            safe_project = self._sanitize_text(project.upper(), 50)
            fig.update_layout(
                title=f'{safe_project} - 社区结构分析',
                height=400,
                showlegend=False,
                margin=dict(b=80)
            )
            
            fig.update_xaxes(tickangle=45)
            
            return fig
            
        except Exception as e:
            return self._create_empty_plot(f"社区图生成失败: {str(e)[:50]}")
    
    def plot_health_radar(self, project='vue'):
        project = self._sanitize_text(project, 50)
        
        try:
            if not self.analyzer or project not in self.results:
                return self._create_empty_plot("无项目数据")
            
            if 'health_score' not in self.results[project]:
                return self._create_empty_plot("无健康度数据")
            
            health = self.results[project]['health_score']
            scores = health.get('detailed_scores', {})
            
            if not scores:
                return self._create_empty_plot("无评分数据")
            
            categories = []
            values = []
            for key, value in scores.items():
                safe_key = self._sanitize_text(key, 20)
                safe_value = max(0.0, min(float(value), 100.0))
                categories.append(safe_key)
                values.append(safe_value)
            
            if len(categories) == 0:
                return self._create_empty_plot("无评分数据")
            
            categories.append(categories[0])
            values.append(values[0])
            
            fig = go.Figure(data=go.Scatterpolar(
                r=values,
                theta=categories,
                fill='toself',
                fillcolor='rgba(52, 152, 219, 0.3)',
                line=dict(color='#3498db', width=3),
                hoverinfo='text',
                text=[f"{cat}: {val:.1f}" for cat, val in zip(categories, values)]
            ))
            
            total_score = health.get('total_score', 0)
            total_score = max(0.0, min(float(total_score), 100.0))
            rating = health.get('rating', 'N/A')
            rating = self._sanitize_text(rating, 20)
            
            safe_project = self._sanitize_text(project.upper(), 50)
            fig.update_layout(
                polar=dict(
                    radialaxis=dict(
                        visible=True,
                        range=[0, max(values)*1.2],
                        tickfont=dict(size=10)
                    ),
                    angularaxis=dict(
                        tickfont=dict(size=11)
                    )
                ),
                title=f'{safe_project} - 健康度分析<br><span style="font-size:16px">总分: {total_score:.1f}/100 ({rating})</span>',
                height=500,
                showlegend=False
            )
            
            return fig
            
        except Exception as e:
            return self._create_empty_plot(f"健康度图生成失败: {str(e)[:50]}")
    
    def plot_bus_factor_chart(self, project='vue'):
        project = self._sanitize_text(project, 50)
        
        try:
            if not self.analyzer or project not in self.results:
                return self._create_empty_plot("无项目数据")
            
            if 'bus_factor' not in self.results[project]:
                return self._create_empty_plot("无巴士因子数据")
            
            bus_data = self.results[project]['bus_factor']
            critical_devs = bus_data.get('critical_developers', [])
            
            if not critical_devs:
                return self._create_empty_plot("无关键开发者数据")
            
            if project not in self.graphs:
                return self._create_empty_plot("无图数据")
            
            G = self.graphs[project]
            
            top_devs = critical_devs[:10]
            influences = []
            valid_devs = []
            
            for dev in top_devs:
                if dev in G.nodes():
                    influence = G.nodes[dev].get('influence', 0)
                    influence = max(0.0, min(float(influence), 1000.0))
                    influences.append(influence)
                    valid_devs.append(self._sanitize_text(dev, 30))
            
            if not influences:
                return self._create_empty_plot("无影响力数据")
            
            fig = make_subplots(
                rows=1, cols=2,
                subplot_titles=('关键贡献者影响力', '风险等级'),
                column_widths=[0.7, 0.3]
            )
            
            fig.add_trace(
                go.Bar(
                    x=valid_devs,
                    y=influences,
                    marker_color='#e74c3c',
                    text=[f"{inf:.1f}" for inf in influences],
                    textposition='auto',
                    name='影响力'
                ),
                row=1, col=1
            )
            
            risk_level = bus_data.get('risk_level', '未知')
            risk_level = self._sanitize_text(risk_level, 20)
            
            risk_color = {
                '高风险': '#e74c3c',
                '中风险': '#f39c12', 
                '低风险': '#2ecc71',
                '无数据': '#95a5a6'
            }.get(risk_level, '#95a5a6')
            
            bus_factor = bus_data.get('bus_factor', 0)
            bus_factor = max(0, min(int(bus_factor), 100))
            
            fig.add_trace(
                go.Indicator(
                    mode="gauge+number",
                    value=bus_factor,
                    title={'text': f"巴士因子<br>{risk_level}"},
                    gauge={
                        'axis': {'range': [0, 30], 'tickwidth': 1},
                        'bar': {'color': risk_color},
                        'steps': [
                            {'range': [0, 3], 'color': 'rgba(231, 76, 60, 0.2)'},
                            {'range': [3, 6], 'color': 'rgba(243, 156, 18, 0.2)'},
                            {'range': [6, 30], 'color': 'rgba(46, 204, 113, 0.2)'}
                        ]
                    }
                ),
                row=1, col=2
            )
            
            safe_project = self._sanitize_text(project.upper(), 50)
            fig.update_layout(
                title=f'{safe_project} - 关键贡献者分析',
                height=400,
                showlegend=False
            )
            
            fig.update_xaxes(tickangle=45, row=1, col=1)
            
            return fig
            
        except Exception as e:
            return self._create_empty_plot(f"巴士因子图生成失败: {str(e)[:50]}")
    
    def plot_project_comparison(self, projects=None):
        try:
            if not self.analyzer:
                return self._create_empty_plot("无分析器数据")
            
            if projects is None:
                projects = self.get_available_projects()[:5]
            
            if len(projects) < 2:
                return self._create_empty_plot("至少需要2个项目进行比较")
            
            safe_projects = [self._sanitize_text(p, 30) for p in projects]
            
            comparison_data = []
            for project in safe_projects:
                if project in self.results:
                    health = self.results[project].get('health_score', {})
                    bus = self.results[project].get('bus_factor', {})
                    metrics = self.results[project].get('basic_metrics', {})
                    
                    health_score = health.get('total_score', 0)
                    health_score = max(0.0, min(float(health_score), 100.0))
                    
                    bus_factor = bus.get('bus_factor', 0)
                    bus_factor = max(0, min(int(bus_factor), 100))
                    
                    developers = metrics.get('node_count', 0)
                    developers = max(0, min(int(developers), 10000))
                    
                    density = metrics.get('density', 0)
                    density = max(0.0, min(float(density), 1.0))
                    
                    rating = health.get('rating', 'N/A')
                    rating = self._sanitize_text(rating, 20)
                    
                    comparison_data.append({
                        'project': project,
                        'health_score': health_score,
                        'bus_factor': bus_factor,
                        'developers': developers,
                        'density': density,
                        'rating': rating
                    })
            
            if len(comparison_data) < 2:
                return self._create_empty_plot("无足够数据进行比较")
            
            df = pd.DataFrame(comparison_data)
            
            fig = make_subplots(
                rows=2, cols=2,
                subplot_titles=('健康度对比', '开发者数量', '巴士因子', '网络密度'),
                vertical_spacing=0.15,
                horizontal_spacing=0.15
            )
            
            fig.add_trace(
                go.Bar(x=df['project'], y=df['health_score'],
                       text=df['rating'],
                       marker_color='#2ecc71',
                       textposition='auto'),
                row=1, col=1
            )
            
            fig.add_trace(
                go.Bar(x=df['project'], y=df['developers'],
                       marker_color='#3498db',
                       textposition='auto'),
                row=1, col=2
            )
            
            fig.add_trace(
                go.Bar(x=df['project'], y=df['bus_factor'],
                       marker_color='#e74c3c',
                       textposition='auto'),
                row=2, col=1
            )
            
            fig.add_trace(
                go.Bar(x=df['project'], y=df['density'],
                       marker_color='#9b59b6',
                       text=[f"{d:.3f}" for d in df['density']],
                       textposition='auto'),
                row=2, col=2
            )
            
            fig.update_layout(
                title='开源项目对比分析',
                height=600,
                showlegend=False,
                margin=dict(b=80)
            )
            
            for i in range(1, 5):
                fig.update_xaxes(tickangle=45, row=(i-1)//2 + 1, col=(i-1)%2 + 1)
            
            return fig
            
        except Exception as e:
            return self._create_empty_plot(f"对比图生成失败: {str(e)[:50]}")
    
    def create_dashboard(self, project='vue'):
        project = self._sanitize_text(project, 50)
        
        try:
            if not self.analyzer or project not in self.graphs:
                return self._create_empty_plot("无项目数据")
            
            G = self.graphs[project]
            
            fig = make_subplots(
                rows=3, cols=3,
                subplot_titles=(
                    '协作网络', '健康度雷达', '关键贡献者',
                    '社区分布', '项目指标', '开发者排名',
                    '网络指标', '风险分析', '社区结构'
                ),
                specs=[
                    [{'type': 'scatter'}, {'type': 'scatterpolar'}, {'type': 'bar'}],
                    [{'type': 'bar'}, {'type': 'indicator'}, {'type': 'table'}],
                    [{'type': 'indicator'}, {'type': 'indicator'}, {'type': 'indicator'}]
                ],
                vertical_spacing=0.1,
                horizontal_spacing=0.1,
                row_heights=[0.4, 0.3, 0.3]
            )
            
            if G.number_of_nodes() > 0:
                try:
                    pos = nx.spring_layout(G, seed=42)
                    
                    edge_x, edge_y = [], []
                    edges_to_show = min(80, len(G.edges()))
                    for edge in list(G.edges())[:edges_to_show]:
                        if edge[0] in pos and edge[1] in pos:
                            x0, y0 = pos[edge[0]]
                            x1, y1 = pos[edge[1]]
                            edge_x.extend([float(x0), float(x1), None])
                            edge_y.extend([float(y0), float(y1), None])
                    
                    fig.add_trace(
                        go.Scatter(x=edge_x, y=edge_y, mode='lines',
                                  line=dict(width=0.5, color='gray'),
                                  hoverinfo='none'),
                        row=1, col=1
                    )
                    
                    node_x, node_y = [], []
                    for node in G.nodes():
                        if node in pos:
                            x, y = pos[node]
                            node_x.append(float(x))
                            node_y.append(float(y))
                    
                    fig.add_trace(
                        go.Scatter(x=node_x, y=node_y, mode='markers',
                                  marker=dict(size=8, color='blue', opacity=0.7)),
                        row=1, col=1
                    )
                except Exception:
                    pass
            
            if project in self.results and 'health_score' in self.results[project]:
                health = self.results[project]['health_score']
                scores = health.get('detailed_scores', {})
                
                if scores:
                    categories = []
                    values = []
                    for key, value in scores.items():
                        safe_key = self._sanitize_text(key, 20)
                        safe_value = max(0.0, min(float(value), 100.0))
                        categories.append(safe_key)
                        values.append(safe_value)
                    
                    if categories:
                        categories.append(categories[0])
                        values.append(values[0])
                        
                        fig.add_trace(
                            go.Scatterpolar(r=values, theta=categories, fill='toself'),
                            row=1, col=2
                        )
            
            if project in self.results and 'bus_factor' in self.results[project]:
                bus = self.results[project]['bus_factor']
                critical_devs = bus.get('critical_developers', [])[:6]
                
                if G and critical_devs:
                    influences = []
                    dev_names = []
                    for dev in critical_devs:
                        if dev in G.nodes():
                            influence = G.nodes[dev].get('influence', 0)
                            influence = max(0.0, min(float(influence), 1000.0))
                            influences.append(influence)
                            dev_names.append(self._sanitize_text(dev, 15))
                    
                    if influences:
                        fig.add_trace(
                            go.Bar(x=dev_names, y=influences),
                            row=1, col=3
                        )
            
            if project in self.results and 'communities' in self.results[project]:
                communities = self.results[project]['communities']['metrics'][:6]
                comm_ids = [f"C{m['community_id']}" for m in communities]
                sizes = [m['size'] for m in communities]
                
                fig.add_trace(
                    go.Bar(x=comm_ids, y=sizes),
                    row=2, col=1
                )
            
            if project in self.results and 'health_score' in self.results[project]:
                health = self.results[project]['health_score']
                total_score = health.get('total_score', 0)
                total_score = max(0.0, min(float(total_score), 100.0))
                
                fig.add_trace(
                    go.Indicator(
                        mode="number",
                        value=total_score,
                        title={'text': "健康度"},
                        number={'suffix': "/100"},
                        domain={'row': 2, 'column': 2}
                    ),
                    row=2, col=2
                )
            
            if G:
                developers = []
                for node in G.nodes():
                    influence = G.nodes[node].get('influence', 0)
                    influence = max(0.0, min(float(influence), 1000.0))
                    developers.append({
                        'name': self._sanitize_text(node, 15),
                        'influence': influence
                    })
                
                developers.sort(key=lambda x: x['influence'], reverse=True)
                top_5 = developers[:5]
                
                table_data = [['排名', '开发者', '影响力']]
                for i, dev in enumerate(top_5):
                    table_data.append([str(i+1), dev['name'], f"{dev['influence']:.1f}"])
                
                fig.add_trace(
                    go.Table(
                        header=dict(values=table_data[0]),
                        cells=dict(values=[[row[i] for row in table_data[1:]] for i in range(3)])
                    ),
                    row=2, col=3
                )
            
            if project in self.results and 'basic_metrics' in self.results[project]:
                metrics = self.results[project]['basic_metrics']
                
                node_count = metrics.get('node_count', 0)
                node_count = max(0, min(int(node_count), 10000))
                
                avg_clustering = metrics.get('avg_clustering', 0)
                avg_clustering = max(0.0, min(float(avg_clustering), 1.0))
                
                density = metrics.get('density', 0)
                density = max(0.0, min(float(density), 1.0))
                
                fig.add_trace(
                    go.Indicator(
                        mode="number",
                        value=node_count,
                        title={'text': "开发者数"},
                        domain={'row': 3, 'column': 1}
                    ),
                    row=3, col=1
                )
                
                fig.add_trace(
                    go.Indicator(
                        mode="number",
                        value=avg_clustering,
                        title={'text': "聚类系数"},
                        number={'valueformat': '.3f'},
                        domain={'row': 3, 'column': 2}
                    ),
                    row=3, col=2
                )
                
                fig.add_trace(
                    go.Indicator(
                        mode="number",
                        value=density,
                        title={'text': "网络密度"},
                        number={'valueformat': '.3f'},
                        domain={'row': 3, 'column': 3}
                    ),
                    row=3, col=3
                )
            
            safe_project = self._sanitize_text(project.upper(), 50)
            fig.update_layout(
                title=f'{safe_project} - 综合分析仪表板',
                height=900,
                showlegend=False
            )
            
            return fig
            
        except Exception as e:
            return self._create_empty_plot(f"仪表板生成失败: {str(e)[:50]}")
    
    def _create_empty_plot(self, message="无数据"):
        safe_message = self._sanitize_text(message, 100)
        fig = go.Figure()
        fig.add_annotation(
            text=safe_message,
            xref="paper", yref="paper",
            x=0.5, y=0.5,
            showarrow=False,
            font=dict(size=16, color='gray')
        )
        fig.update_layout(
            xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
            yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
            plot_bgcolor='white',
            height=400
        )
        return fig
    
    def generate_all_charts(self, project='vue', output_dir='plots'):
        project = self._sanitize_text(project, 50)
        output_dir = self._sanitize_text(output_dir, 100)
        
        os.makedirs(output_dir, exist_ok=True)
        
        if not self.analyzer or project not in self.results:
            print(f"[WARNING] 项目 '{project}' 无数据")
            return {}
        
        charts = {}
        
        print(f"[VISUALIZER] 为项目 '{project}' 生成图表...")
        
        try:
            network_2d = self.plot_network_2d(project)
            if network_2d.data:
                safe_filename = f"{project}_network_2d.html"
                safe_filename = re.sub(r'[^\w\-\.]', '_', safe_filename)[:100]
                network_2d.write_html(f'{output_dir}/{safe_filename}')
                charts['network_2d'] = f'{output_dir}/{safe_filename}'
            
            health_radar = self.plot_health_radar(project)
            if health_radar.data:
                safe_filename = f"{project}_health_radar.html"
                safe_filename = re.sub(r'[^\w\-\.]', '_', safe_filename)[:100]
                health_radar.write_html(f'{output_dir}/{safe_filename}')
                charts['health_radar'] = f'{output_dir}/{safe_filename}'
            
            community_heat = self.plot_community_heatmap(project)
            if community_heat.data:
                safe_filename = f"{project}_community_heat.html"
                safe_filename = re.sub(r'[^\w\-\.]', '_', safe_filename)[:100]
                community_heat.write_html(f'{output_dir}/{safe_filename}')
                charts['community_heat'] = f'{output_dir}/{safe_filename}'
            
            bus_factor = self.plot_bus_factor_chart(project)
            if bus_factor.data:
                safe_filename = f"{project}_bus_factor.html"
                safe_filename = re.sub(r'[^\w\-\.]', '_', safe_filename)[:100]
                bus_factor.write_html(f'{output_dir}/{safe_filename}')
                charts['bus_factor'] = f'{output_dir}/{safe_filename}'
            
            if 'temporal' in self.results[project] and self.results[project]['temporal']:
                timeline = self.plot_timeline(project)
                if timeline.data:
                    safe_filename = f"{project}_timeline.html"
                    safe_filename = re.sub(r'[^\w\-\.]', '_', safe_filename)[:100]
                    timeline.write_html(f'{output_dir}/{safe_filename}')
                    charts['timeline'] = f'{output_dir}/{safe_filename}'
            
            dashboard = self.create_dashboard(project)
            if dashboard.data:
                safe_filename = f"{project}_dashboard.html"
                safe_filename = re.sub(r'[^\w\-\.]', '_', safe_filename)[:100]
                dashboard.write_html(f'{output_dir}/{safe_filename}')
                charts['dashboard'] = f'{output_dir}/{safe_filename}'
            
            report_path = self._generate_report(project, output_dir)
            if report_path:
                charts['report'] = report_path
            
            print(f"[SUCCESS] 完成项目 '{project}' 的图表生成")
            
        except Exception as e:
            print(f"[ERROR] 生成图表时出错: {str(e)[:100]}")
        
        return charts
    
    def generate_comparison_chart(self, projects=None, output_dir='plots'):
        if not projects:
            projects = self.get_available_projects()[:3]
        
        safe_projects = [self._sanitize_text(p, 30) for p in projects]
        
        if len(safe_projects) < 2:
            print("[WARNING] 需要至少2个项目进行比较")
            return None
        
        output_dir = self._sanitize_text(output_dir, 100)
        os.makedirs(output_dir, exist_ok=True)
        
        print(f"[VISUALIZER] 生成项目对比图: {safe_projects}")
        
        try:
            comparison = self.plot_project_comparison(safe_projects)
            if comparison.data:
                safe_projects_str = "_".join(safe_projects)
                safe_projects_str = re.sub(r'[^\w\-]', '_', safe_projects_str)[:100]
                filename = f'{output_dir}/comparison_{safe_projects_str}.html'
                comparison.write_html(filename)
                print(f"[SUCCESS] 对比图已保存: {filename}")
                return filename
        except Exception as e:
            print(f"[ERROR] 生成对比图失败: {str(e)[:100]}")
        
        return None
    
    def _generate_report(self, project='vue', output_dir='plots'):
        project = self._sanitize_text(project, 50)
        output_dir = self._sanitize_text(output_dir, 100)
        
        try:
            if project not in self.results:
                return None
            
            results = self.results[project]
            
            basic_metrics = results.get('basic_metrics', {})
            health_score = results.get('health_score', {})
            bus_factor = results.get('bus_factor', {})
            communities = results.get('communities', {})
            
            node_count = basic_metrics.get('node_count', 0)
            edge_count = basic_metrics.get('edge_count', 0)
            density = basic_metrics.get('density', 0)
            avg_clustering = basic_metrics.get('avg_clustering', 0)
            avg_degree = basic_metrics.get('avg_degree', 0)
            is_connected = basic_metrics.get('is_connected', False)
            
            total_score = health_score.get('total_score', 0)
            rating = health_score.get('rating', 'N/A')
            detailed_scores = health_score.get('detailed_scores', {})
            
            bus_factor_val = bus_factor.get('bus_factor', 0)
            risk_level = bus_factor.get('risk_level', '未知')
            coverage = bus_factor.get('coverage', 0)
            
            num_communities = communities.get('num_communities', 0)
            community_metrics = communities.get('metrics', [])
            
            report = f"""
# {self._sanitize_text(project.upper(), 50)} 开源项目分析报告
> 生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## 📊 基础指标
- **开发者数量**: {node_count}
- **协作关系**: {edge_count}
- **网络密度**: {density:.4f}
- **平均聚类系数**: {avg_clustering:.3f}
- **平均连接数**: {avg_degree:.1f}
- **连通性**: {'是' if is_connected else '否'}

## 🏥 健康度分析
- **总分**: {total_score:.1f}/100
- **评级**: {rating}

### 各项得分:
"""
            
            for category, score in detailed_scores.items():
                safe_category = self._sanitize_text(category, 20)
                report += f"- **{safe_category}**: {score:.1f}分\n"
            
            report += f"""
## ⚠️ 风险分析
- **巴士因子**: {bus_factor_val}
- **风险等级**: {risk_level}
- **覆盖率**: {coverage:.1%}

### 关键开发者 (前5名):
"""
            
            critical_devs = bus_factor.get('critical_developers', [])[:5]
            for i, dev in enumerate(critical_devs):
                safe_dev = self._sanitize_text(dev, 30)
                report += f"{i+1}. {safe_dev}\n"
            
            report += f"""
## 👥 社区结构
- **社区数量**: {num_communities}
"""
            
            if community_metrics:
                sizes = [c['size'] for c in community_metrics if 'size' in c]
                if sizes:
                    report += f"- **最大社区**: {max(sizes)} 人\n"
                    report += f"- **最小社区**: {min(sizes)} 人\n"
            
            report += f"""
## 💡 改进建议
"""
            
            recommendations = health_score.get('recommendations', [])
            for rec in recommendations[:5]:
                safe_rec = self._sanitize_text(rec, 100)
                report += f"- {safe_rec}\n"
            
            report += f"""
## 📈 总结
项目整体健康度 **{rating}**，协作网络{'连通' if is_connected else '不连通'}，风险等级为 **{risk_level}**。
"""
            
            safe_filename = f"{project}_report.md"
            safe_filename = re.sub(r'[^\w\-\.]', '_', safe_filename)[:100]
            report_path = f'{output_dir}/{safe_filename}'
            
            with open(report_path, 'w', encoding='utf-8') as f:
                f.write(report)
            
            print(f"  分析报告已生成: {report_path}")
            return report_path
            
        except Exception as e:
            print(f"  报告生成失败: {str(e)[:100]}")
            return None

if __name__ == "__main__":
    print("="*60)
    print("开源项目可视化分析系统")
    print("="*60)
    
    try:
        from analyzer import EnhancedAnalyzer
        
        print("[INFO] 正在加载数据...")
        analyzer = EnhancedAnalyzer()
        
        projects = analyzer.get_available_projects()
        print(f"[INFO] 可用项目: {projects[:10]}")
        
        if not projects:
            print("[ERROR] 无可用项目数据")
            exit(1)
        
        print(f"[INFO] 开始分析 {len(projects[:3])} 个项目...")
        results = analyzer.analyze_all(projects[:3])
        
        if not results:
            print("[ERROR] 分析失败，无结果")
            exit(1)
        
        visualizer = EnhancedVisualizer(analyzer)
        
        all_charts = {}
        for project in projects[:3]:
            print(f"\n{'='*40}")
            print(f"[INFO] 处理项目: {project}")
            print('='*40)
            
            charts = visualizer.generate_all_charts(project)
            all_charts[project] = charts
        
        print(f"\n[INFO] 生成项目对比图...")
        comparison_path = visualizer.generate_comparison_chart(projects[:3])
        
        print(f"\n{'='*60}")
        print("[SUCCESS] 所有分析完成！")
        print("="*60)
        
        print("\n生成的文件:")
        for project, charts in all_charts.items():
            safe_project = visualizer._sanitize_text(project, 30)
            print(f"\n[{safe_project.upper()}]:")
            for chart_type, path in charts.items():
                safe_path = visualizer._sanitize_text(path, 100)
                print(f"  • {safe_path}")
        
        if comparison_path:
            safe_path = visualizer._sanitize_text(comparison_path, 100)
            print(f"\n[对比图]:")
            print(f"  • {safe_path}")
        
        print(f"\n{'='*60}")
        
    except ImportError as e:
        print(f"[ERROR] 导入模块失败: {str(e)[:100]}")
    except Exception as e:
        print(f"[ERROR] 系统错误: {str(e)[:100]}")