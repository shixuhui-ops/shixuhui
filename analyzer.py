import pandas as pd
import networkx as nx
import numpy as np
from datetime import datetime
import community as community_louvain
import json
import re
import os
import sys
from pathlib import Path
from typing import Dict, List, Any, Optional

class EnhancedAnalyzer:
    def __init__(self, nodes_path=None, edges_path=None):
        # 如果没有指定路径，尝试自动查找
        if nodes_path is None or edges_path is None:
            nodes_path, edges_path = self._find_data_files()
        
        # 确保路径是字符串
        self.nodes_path = str(nodes_path)
        self.edges_path = str(edges_path)
        
        print(f"[DEBUG] 节点文件路径: {self.nodes_path}")
        print(f"[DEBUG] 边文件路径: {self.edges_path}")
        
        # 验证文件是否存在
        if not os.path.exists(self.nodes_path):
            raise FileNotFoundError(f"节点文件不存在: {self.nodes_path}")
        if not os.path.exists(self.edges_path):
            raise FileNotFoundError(f"边文件不存在: {self.edges_path}")
        
        try:
            print(f"[ANALYZER] 加载节点数据: {os.path.basename(self.nodes_path)}")
            self.df_nodes = pd.read_csv(self.nodes_path)
            print(f"[ANALYZER] 加载边数据: {os.path.basename(self.edges_path)}")
            self.df_edges = pd.read_csv(self.edges_path)
        except Exception as e:
            print(f"[ERROR] 加载数据失败: {str(e)[:100]}")
            # 打印更多错误信息
            import traceback
            traceback.print_exc()
            self.df_nodes = pd.DataFrame()
            self.df_edges = pd.DataFrame()
        
        self.graphs = {}
        self.results = {}
        
        if not self.df_nodes.empty and 'project' in self.df_nodes.columns:
            available_projects = self.df_nodes['project'].unique()
            print(f"[ANALYZER] 可用项目: {list(available_projects)[:10]}")
            print(f"[ANALYZER] 总计 {len(self.df_nodes)} 个开发者节点")
            print(f"[ANALYZER] 总计 {len(self.df_edges)} 个协作关系")
            
            # 打印数据预览
            print("\n[DEBUG] 数据预览:")
            print("节点列名:", list(self.df_nodes.columns))
            print("边列名:", list(self.df_edges.columns))
            if len(self.df_nodes) > 0:
                print("首行节点数据:", self.df_nodes.iloc[0].to_dict())
            if len(self.df_edges) > 0:
                print("首行边数据:", self.df_edges.iloc[0].to_dict())
        else:
            print("[WARNING] 数据为空或格式不正确")
            print("[DEBUG] 节点数据形状:", self.df_nodes.shape if not self.df_nodes.empty else "空")
            print("[DEBUG] 边数据形状:", self.df_edges.shape if not self.df_edges.empty else "空")
    
    def _find_data_files(self):
        """自动查找数据文件"""
        data_dir = Path('data/raw')
        
        print(f"[FIND] 查找数据目录: {data_dir.absolute()}")
        
        # 检查目录是否存在
        if not data_dir.exists():
            print(f"[ERROR] 数据目录不存在: {data_dir}")
            # 尝试创建目录
            try:
                data_dir.mkdir(parents=True, exist_ok=True)
                print(f"[INFO] 已创建数据目录: {data_dir}")
            except:
                pass
            
            raise FileNotFoundError(f"数据目录不存在: {data_dir}。请先运行 data_fetcher.py")
        
        # 列出目录下的文件
        files = list(data_dir.glob('*'))
        print(f"[FIND] 目录下文件列表:")
        for f in files:
            print(f"  - {f.name}")
        
        # 首选固定的完整文件名
        full_nodes = data_dir / 'developer_nodes_full.csv'
        full_edges = data_dir / 'developer_edges_full.csv'
        
        if full_nodes.exists() and full_edges.exists():
            print(f"[FIND] 找到完整数据文件")
            print(f"  节点文件: {full_nodes}")
            print(f"  边文件: {full_edges}")
            return full_nodes, full_edges
        
        # 如果没有找到完整文件，查找任何CSV文件
        print(f"[FIND] 未找到完整文件，查找任何CSV文件...")
        
        node_files = list(data_dir.glob('developer_nodes*.csv'))
        edge_files = list(data_dir.glob('developer_edges*.csv'))
        
        print(f"[FIND] 找到节点文件: {[f.name for f in node_files]}")
        print(f"[FIND] 找到边文件: {[f.name for f in edge_files]}")
        
        if not node_files:
            # 尝试其他可能的文件名
            node_files = list(data_dir.glob('*nodes*.csv'))
            print(f"[FIND] 扩展查找节点文件: {[f.name for f in node_files]}")
        
        if not edge_files:
            # 尝试其他可能的文件名
            edge_files = list(data_dir.glob('*edges*.csv'))
            print(f"[FIND] 扩展查找边文件: {[f.name for f in edge_files]}")
        
        if not node_files:
            raise FileNotFoundError(f"未找到节点数据文件，请先运行 data_fetcher.py")
        
        if not edge_files:
            raise FileNotFoundError(f"未找到边数据文件，请先运行 data_fetcher.py")
        
        # 按修改时间排序，获取最新的文件
        latest_nodes = max(node_files, key=lambda x: x.stat().st_mtime)
        latest_edges = max(edge_files, key=lambda x: x.stat().st_mtime)
        
        print(f"[FIND] 使用最新的节点文件: {latest_nodes}")
        print(f"[FIND] 使用最新的边文件: {latest_edges}")
        
        return latest_nodes, latest_edges
    
    def _validate_file_path(self, filepath: str):
        """验证文件路径 - 现在只是检查是否存在"""
        if not isinstance(filepath, str):
            filepath = str(filepath)
        
        # 清理路径
        filepath = filepath.strip()
        
        # 检查文件是否存在
        if not os.path.exists(filepath):
            # 尝试使用绝对路径
            abs_path = os.path.abspath(filepath)
            if os.path.exists(abs_path):
                return abs_path
            
            print(f"[DEBUG] 文件路径验证失败: {filepath}")
            print(f"[DEBUG] 当前工作目录: {os.getcwd()}")
            print(f"[DEBUG] 绝对路径尝试: {abs_path}")
            
            raise FileNotFoundError(f"文件不存在: {filepath}")
        
        return filepath
    
    def _sanitize_project_name(self, project: str) -> str:
        if not isinstance(project, str):
            project = str(project)
        project = re.sub(r'[^\w\-]', '', project)
        if len(project) > 100:
            project = project[:100]
        return project
    
    def get_available_projects(self):
        if self.df_nodes.empty or 'project' not in self.df_nodes.columns:
            print("[WARNING] 无法获取项目列表: 数据为空或缺少'project'列")
            return []
        
        projects = self.df_nodes['project'].unique()
        safe_projects = [self._sanitize_project_name(p) for p in projects]
        result = sorted([p for p in safe_projects if p])
        print(f"[INFO] 找到 {len(result)} 个项目")
        return result
    
    def build_project_graph(self, project='vue', min_weight=0.1):
        project = self._sanitize_project_name(project)
        min_weight = max(0.0, min(float(min_weight), 1.0))
        
        G = nx.Graph()
        
        if self.df_nodes.empty:
            print(f"[WARNING] 项目 '{project}' 没有数据")
            self.graphs[project] = G
            return G
        
        try:
            project_nodes = self.df_nodes[self.df_nodes['project'] == project]
            print(f"[DEBUG] 项目 '{project}' 找到 {len(project_nodes)} 个节点")
        except Exception as e:
            print(f"[ERROR] 筛选项目节点失败: {str(e)}")
            project_nodes = pd.DataFrame()
        
        if len(project_nodes) == 0:
            print(f"[WARNING] 项目 '{project}' 没有数据")
            self.graphs[project] = G
            return G
        
        node_count = 0
        for _, row in project_nodes.iterrows():
            try:
                developer = str(row['developer'])[:50]
                influence = float(row['influence']) if 'influence' in row else 1.0
                influence = max(0.0, min(influence, 1000.0))
                G.add_node(developer, influence=influence)
                node_count += 1
            except Exception as e:
                print(f"[WARNING] 添加节点失败: {str(e)}")
                continue
        
        print(f"[DEBUG] 成功添加 {node_count} 个节点到图中")
        
        try:
            project_edges = self.df_edges[self.df_edges['project'] == project]
            print(f"[DEBUG] 项目 '{project}' 找到 {len(project_edges)} 条边")
        except Exception as e:
            print(f"[ERROR] 筛选项目边失败: {str(e)}")
            project_edges = pd.DataFrame()
        
        edges_added = 0
        edges_skipped = 0
        for _, row in project_edges.iterrows():
            try:
                weight = float(row['collab_weight'])
                weight = max(0.0, min(weight, 1.0))
                
                if weight >= min_weight:
                    dev1 = str(row['developer1'])[:50]
                    dev2 = str(row['developer2'])[:50]
                    
                    if dev1 in G.nodes() and dev2 in G.nodes():
                        G.add_edge(dev1, dev2, weight=weight)
                        edges_added += 1
                    else:
                        edges_skipped += 1
            except (ValueError, TypeError) as e:
                print(f"[WARNING] 处理边数据失败: {str(e)}")
                continue
        
        self.graphs[project] = G
        print(f"[GRAPH] {project}: {G.number_of_nodes()}节点, {edges_added}边 (跳过{edges_skipped}条边)")
        return G
    
    def compute_network_metrics(self, project='vue'):
        project = self._sanitize_project_name(project)
        
        if project not in self.graphs:
            self.build_project_graph(project)
        
        G = self.graphs[project]
        
        if G.number_of_nodes() == 0:
            return {
                'project': project,
                'node_count': 0,
                'edge_count': 0,
                'density': 0,
                'avg_clustering': 0,
                'avg_degree': 0,
                'components': 0,
                'is_connected': False,
                'avg_path_length': None
            }
        
        try:
            density = nx.density(G) if G.number_of_nodes() > 1 else 0
            density = max(0.0, min(density, 1.0))
            
            avg_clustering = nx.average_clustering(G) if G.number_of_nodes() > 0 else 0
            avg_clustering = max(0.0, min(avg_clustering, 1.0))
            
            degrees = [d for _, d in G.degree()]
            avg_degree = np.mean(degrees) if degrees else 0
            avg_degree = max(0.0, avg_degree)
            
            components = nx.number_connected_components(G)
            
            is_connected = nx.is_connected(G) if G.number_of_nodes() > 0 else False
            
            avg_path_length = None
            if is_connected and G.number_of_nodes() > 1:
                try:
                    avg_path_length = nx.average_shortest_path_length(G)
                    avg_path_length = max(0.0, avg_path_length)
                except:
                    avg_path_length = None
            
            metrics = {
                'project': project,
                'node_count': G.number_of_nodes(),
                'edge_count': G.number_of_edges(),
                'density': round(density, 4),
                'avg_clustering': round(avg_clustering, 3),
                'avg_degree': round(avg_degree, 1),
                'components': components,
                'is_connected': is_connected,
                'avg_path_length': round(avg_path_length, 2) if avg_path_length else None
            }
        except Exception as e:
            print(f"[ERROR] 计算网络指标失败: {str(e)[:100]}")
            metrics = {
                'project': project,
                'node_count': G.number_of_nodes(),
                'edge_count': G.number_of_edges(),
                'density': 0,
                'avg_clustering': 0,
                'avg_degree': 0,
                'components': 0,
                'is_connected': False,
                'avg_path_length': None
            }
        
        return metrics
    
    def detect_communities(self, project='vue'):
        project = self._sanitize_project_name(project)
        
        if project not in self.graphs:
            self.build_project_graph(project)
        
        G = self.graphs[project]
        
        if G.number_of_nodes() < 2:
            return {
                'partition': {},
                'communities': {},
                'metrics': [],
                'num_communities': 0
            }
        
        try:
            G_weighted = nx.Graph()
            for u, v, data in G.edges(data=True):
                weight = data.get('weight', 1.0)
                weight = max(0.0, min(weight, 1.0))
                G_weighted.add_edge(u, v, weight=weight)
            
            partition = community_louvain.best_partition(G_weighted, weight='weight')
        except Exception as e:
            print(f"[WARNING] Louvain社区检测失败，使用简单分区: {str(e)}")
            partition = {node: i for i, node in enumerate(G.nodes())}
        
        communities = {}
        for node, comm_id in partition.items():
            communities.setdefault(comm_id, []).append(node)
        
        community_metrics = []
        for comm_id, members in communities.items():
            if len(members) > 0:
                subgraph = G.subgraph(members)
                
                influences = []
                for n in members:
                    if n in G.nodes():
                        influence = G.nodes[n].get('influence', 0)
                        influence = max(0.0, min(influence, 1000.0))
                        influences.append(influence)
                
                avg_influence = np.mean(influences) if influences else 0
                avg_influence = max(0.0, avg_influence)
                
                density = nx.density(subgraph) if len(members) > 1 else 0
                density = max(0.0, min(density, 1.0))
                
                top_members = []
                member_influences = []
                for n in members:
                    if n in G.nodes():
                        influence = G.nodes[n].get('influence', 0)
                        influence = max(0.0, min(influence, 1000.0))
                        member_influences.append((n, influence))
                
                member_influences.sort(key=lambda x: x[1], reverse=True)
                top_members = member_influences[:3]
                
                community_metrics.append({
                    'community_id': int(comm_id),
                    'size': len(members),
                    'density': round(density, 3),
                    'avg_influence': round(avg_influence, 1),
                    'top_members': [(str(name)[:30], round(inf, 1)) for name, inf in top_members]
                })
        
        community_metrics.sort(key=lambda x: x['size'], reverse=True)
        
        return {
            'partition': {str(k)[:50]: int(v) for k, v in partition.items()},
            'communities': {int(k): [str(m)[:50] for m in v] for k, v in communities.items()},
            'metrics': community_metrics,
            'num_communities': len(communities)
        }
    
    def compute_bus_factor(self, project='vue', threshold=0.75):
        project = self._sanitize_project_name(project)
        threshold = max(0.5, min(float(threshold), 1.0))
        
        if project not in self.graphs:
            self.build_project_graph(project)
        
        G = self.graphs[project]
        
        if G.number_of_nodes() == 0:
            return {
                'bus_factor': 0,
                'critical_developers': [],
                'threshold': threshold,
                'risk_level': '无数据',
                'coverage': 0
            }
        
        influences = []
        for node in G.nodes():
            influence = G.nodes[node].get('influence', 0)
            influence = max(0.0, min(influence, 1000.0))
            influences.append((str(node)[:50], influence))
        
        influences.sort(key=lambda x: x[1], reverse=True)
        
        total_influence = sum(inf for _, inf in influences)
        if total_influence == 0:
            return {
                'bus_factor': 0,
                'critical_developers': [],
                'threshold': threshold,
                'risk_level': '无数据',
                'coverage': 0
            }
        
        cumulative = 0
        bus_factor = 0
        critical_devs = []
        
        for i, (developer, influence) in enumerate(influences):
            cumulative += influence
            critical_devs.append(developer)
            if cumulative / total_influence >= threshold:
                bus_factor = i + 1
                break
        
        if bus_factor == 0:
            bus_factor = len(influences)
        
        if bus_factor <= 3:
            risk_level = '高风险'
        elif bus_factor <= 6:
            risk_level = '中风险'
        else:
            risk_level = '低风险'
        
        coverage = cumulative / total_influence if total_influence > 0 else 0
        coverage = max(0.0, min(coverage, 1.0))
        
        return {
            'bus_factor': bus_factor,
            'critical_developers': critical_devs[:bus_factor],
            'threshold': threshold,
            'risk_level': risk_level,
            'coverage': round(coverage, 3)
        }
    
    def compute_health_score(self, project='vue'):
        project = self._sanitize_project_name(project)
        
        if project not in self.graphs:
            self.build_project_graph(project)
        
        G = self.graphs[project]
        
        if G.number_of_nodes() == 0:
            return {
                'total_score': 0,
                'rating': '无数据',
                'detailed_scores': {
                    'structure': 0,
                    'balance': 0,
                    'core_health': 0,
                    'community': 0
                },
                'recommendations': ['项目数据不足']
            }
        
        scores = {}
        
        try:
            density = nx.density(G) if G.number_of_nodes() > 1 else 0
            scores['structure'] = min(40, max(0, density * 200))
        except:
            scores['structure'] = 0
        
        try:
            degrees = [d for _, d in G.degree()]
            if degrees:
                degree_std = np.std(degrees)
                degree_std = max(0.0, degree_std)
                balance_score = max(0, 25 - degree_std * 2)
                scores['balance'] = min(30, balance_score)
            else:
                scores['balance'] = 0
        except:
            scores['balance'] = 0
        
        try:
            influences = []
            for n in G.nodes():
                influence = G.nodes[n].get('influence', 0)
                influence = max(0.0, min(influence, 1000.0))
                influences.append(influence)
            
            if influences:
                top5_influence = sorted(influences, reverse=True)[:5]
                total_influence = sum(influences)
                
                if total_influence > 0:
                    top5_ratio = sum(top5_influence) / total_influence
                    top5_ratio = max(0.0, min(top5_ratio, 1.0))
                    
                    if 0.3 <= top5_ratio <= 0.6:
                        core_score = 20
                    else:
                        deviation = min(abs(top5_ratio - 0.3), abs(top5_ratio - 0.6))
                        core_score = max(0, 20 - deviation * 30)
                    scores['core_health'] = core_score
                else:
                    scores['core_health'] = 0
            else:
                scores['core_health'] = 0
        except:
            scores['core_health'] = 0
        
        try:
            comm_result = self.detect_communities(project)
            num_comm = comm_result['num_communities']
            
            if G.number_of_nodes() >= 10:
                if 3 <= num_comm <= 8:
                    comm_score = 10
                else:
                    deviation = min(abs(num_comm - 3), abs(num_comm - 8))
                    comm_score = max(0, 10 - deviation * 1.5)
            else:
                if 1 <= num_comm <= 2:
                    comm_score = 10
                else:
                    comm_score = 5
            
            scores['community'] = comm_score
        except:
            scores['community'] = 0
        
        total_score = sum(scores.values())
        total_score = max(0, min(total_score, 100))
        
        if total_score >= 85:
            rating = '优秀'
        elif total_score >= 70:
            rating = '良好'
        elif total_score >= 60:
            rating = '一般'
        elif total_score >= 30:
            rating = '待改进'
        else:
            rating = '风险高'
        
        return {
            'total_score': round(total_score, 1),
            'rating': rating,
            'detailed_scores': {k: round(v, 1) for k, v in scores.items()},
            'recommendations': self._generate_recommendations(scores, project)
        }
    
    def _generate_recommendations(self, scores, project):
        recs = []
        
        if scores.get('structure', 0) < 20:
            recs.append("网络密度较低，建议促进更多协作")
        
        if scores.get('balance', 0) < 15:
            recs.append("协作分布不均，建议引导核心成员帮助新人")
        
        if scores.get('core_health', 0) < 10:
            recs.append("核心贡献过于集中或分散，需平衡核心团队")
        
        if scores.get('community', 0) < 5:
            recs.append("社区结构不合理，可能需重组协作小组")
        
        if not recs:
            recs.append("社区状态健康，继续保持")
        
        return recs[:5]
    
    def analyze_all(self, projects=None):
        if projects is None:
            projects = self.get_available_projects()
        else:
            safe_projects = []
            for p in projects:
                safe_p = self._sanitize_project_name(p)
                if safe_p:
                    safe_projects.append(safe_p)
            projects = safe_projects
        
        if not projects:
            print("[WARNING] 没有可分析的项目")
            return {}
        
        all_results = {}
        
        for project in projects[:20]:  # 限制分析数量
            print(f"\n[ANALYSIS] 分析项目: {project}")
            
            try:
                G = self.build_project_graph(project)
                
                if G.number_of_nodes() == 0:
                    print(f"[WARNING] 项目 {project} 无数据，跳过")
                    continue
                
                results = {
                    'basic_metrics': self.compute_network_metrics(project),
                    'communities': self.detect_communities(project),
                    'bus_factor': self.compute_bus_factor(project),
                    'health_score': self.compute_health_score(project),
                    'temporal': self.temporal_analysis(project) if 'month' in self.df_nodes.columns else None
                }
                
                all_results[project] = results
                
                health = results['health_score']
                bus = results['bus_factor']
                print(f"  健康度: {health['total_score']}/100 ({health['rating']})")
                print(f"  巴士因子: {bus['bus_factor']} ({bus['risk_level']})")
                print(f"  开发者数: {results['basic_metrics']['node_count']}")
                print(f"  社区数: {results['communities']['num_communities']}")
                
            except Exception as e:
                print(f"[ERROR] 分析项目 {project} 时出错: {str(e)[:100]}")
                import traceback
                traceback.print_exc()
                continue
        
        self.results = all_results
        print(f"\n[SUCCESS] 完成 {len(all_results)} 个项目分析")
        return all_results
    
    def temporal_analysis(self, project='vue'):
        project = self._sanitize_project_name(project)
        
        if 'month' not in self.df_nodes.columns:
            return {"error": "无时序数据"}
        
        try:
            project_nodes = self.df_nodes[self.df_nodes['project'] == project]
            project_edges = self.df_edges[self.df_edges['project'] == project]
        except Exception:
            return {"error": "项目无数据"}
        
        if len(project_nodes) == 0:
            return {"error": "项目无数据"}
        
        months = []
        try:
            months = sorted(project_nodes['month'].unique())[-6:]
        except:
            return {"error": "无时序数据"}
        
        temporal_metrics = []
        
        for month in months:
            month_str = str(month)[:7]
            
            try:
                month_nodes = project_nodes[project_nodes['month'] == month]
                month_edges = project_edges[project_edges['month'] == month]
            except Exception:
                continue
            
            G_month = nx.Graph()
            for _, row in month_nodes.iterrows():
                developer = str(row['developer'])[:50]
                influence = float(row['influence']) if 'influence' in row else 1.0
                influence = max(0.0, min(influence, 1000.0))
                G_month.add_node(developer, influence=influence)
            
            for _, row in month_edges.iterrows():
                dev1 = str(row['developer1'])[:50]
                dev2 = str(row['developer2'])[:50]
                if dev1 in G_month.nodes() and dev2 in G_month.nodes():
                    weight = float(row['collab_weight']) if 'collab_weight' in row else 0.1
                    weight = max(0.0, min(weight, 1.0))
                    G_month.add_edge(dev1, dev2, weight=weight)
            
            if G_month.number_of_nodes() > 0:
                density = nx.density(G_month) if G_month.number_of_nodes() > 1 else 0
                density = max(0.0, min(density, 1.0))
                
                temporal_metrics.append({
                    'month': month_str,
                    'developers': G_month.number_of_nodes(),
                    'collaborations': G_month.number_of_edges(),
                    'density': round(density, 4),
                    'new_developers': 0
                })
        
        return {
            'temporal_data': temporal_metrics,
            'growth_rate': self._compute_growth_rate(temporal_metrics)
        }
    
    def _compute_growth_rate(self, temporal_data):
        if len(temporal_data) < 2:
            return None
        
        latest = temporal_data[-1]
        oldest = temporal_data[0]
        
        if oldest['developers'] == 0 or oldest['collaborations'] == 0:
            return None
        
        developer_growth = latest['developers'] / oldest['developers'] - 1
        collab_growth = latest['collaborations'] / oldest['collaborations'] - 1
        
        developer_growth = max(-1.0, min(developer_growth, 10.0))
        collab_growth = max(-1.0, min(collab_growth, 10.0))
        
        density_change = latest['density'] - oldest['density']
        density_change = max(-1.0, min(density_change, 1.0))
        
        return {
            'developer_growth': round(developer_growth, 3),
            'collab_growth': round(collab_growth, 3),
            'density_change': round(density_change, 4)
        }
    
    def save_results(self, output_dir='results'):
        import os
        os.makedirs(output_dir, exist_ok=True)
        
        if not self.results:
            print("[WARNING] 没有分析结果可保存")
            return None
        
        try:
            with open(f'{output_dir}/analysis_results.json', 'w', encoding='utf-8') as f:
                json.dump(self.results, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"[ERROR] 保存JSON结果失败: {str(e)[:100]}")
            return None
        
        summary_data = []
        for project, results in self.results.items():
            safe_project = self._sanitize_project_name(project)
            
            try:
                summary_data.append({
                    'project': safe_project,
                    'health_score': results['health_score']['total_score'],
                    'health_rating': results['health_score']['rating'],
                    'bus_factor': results['bus_factor']['bus_factor'],
                    'risk_level': results['bus_factor']['risk_level'],
                    'num_communities': results['communities']['num_communities'],
                    'developers': results['basic_metrics']['node_count'],
                    'collaborations': results['basic_metrics']['edge_count'],
                    'density': results['basic_metrics']['density']
                })
            except Exception:
                continue
        
        try:
            df_summary = pd.DataFrame(summary_data)
            df_summary.to_csv(f'{output_dir}/summary.csv', index=False)
            print(f"[SUCCESS] 结果已保存到 {output_dir}/ 目录")
            
            print("\n" + "="*50)
            print("项目分析摘要:")
            print("="*50)
            print(df_summary.to_string(index=False))
            
            return df_summary
        except Exception as e:
            print(f"[ERROR] 保存CSV结果失败: {str(e)[:100]}")
            return None

def main():
    print("="*60)
    print("增强型开源项目分析器")
    print("="*60)
    
    try:
        # 添加更多调试信息
        print(f"[MAIN] 当前工作目录: {os.getcwd()}")
        print(f"[MAIN] Python版本: {sys.version}")
        
        analyzer = EnhancedAnalyzer()
        
        results = analyzer.analyze_all()
        
        analyzer.save_results()
        
        print("\n" + "="*60)
        print("分析完成！")
        print("="*60)
    except Exception as e:
        print(f"[ERROR] 分析失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main())