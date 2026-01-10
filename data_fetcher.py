import requests
import pandas as pd
import yaml
import time
import re
from datetime import datetime, timedelta
import os
from pathlib import Path
import json
import hashlib

class DataFetcher:
    def __init__(self, config_path='config.yaml'):
        with open(config_path, 'r', encoding='utf-8') as f:
            self.config = yaml.safe_load(f)
        
        self.base_url = self.config.get('api', {}).get('base_url', '')
        self.projects = self.config.get('projects', [])
        self.data_dir = Path(self.config.get('paths', {}).get('raw_data', 'data/raw'))
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        self.timeout = self.config.get('security', {}).get('timeout', 30)
        self.max_retries = self.config.get('security', {}).get('max_retries', 3)
        
        self.failed_projects = []
        
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'OpenSourceMonitor/1.0',
            'Accept': 'application/json'
        })
    
    def _sanitize_project_name(self, project: str) -> str:
        project = re.sub(r'[^\w\-/\.]', '', project)
        if len(project) > 100:
            project = project[:100]
        return project
    
    def _validate_date_format(self, date_str: str) -> bool:
        try:
            datetime.strptime(date_str, '%Y-%m-%d')
            return True
        except ValueError:
            return False
    
    def fetch_developer_network(self, project, start_date=None, end_date=None):
        project = self._sanitize_project_name(project)
        
        if start_date and not self._validate_date_format(start_date):
            raise ValueError(f"无效的开始日期格式: {start_date}")
        if end_date and not self._validate_date_format(end_date):
            raise ValueError(f"无效的结束日期格式: {end_date}")
        
        params = {}
        if start_date and end_date:
            params['since'] = start_date
            params['until'] = end_date
        
        url = f"{self.base_url}/github/{project}/developer_network.json"
        
        if len(url) > 2000:
            raise ValueError("URL过长")
        
        for attempt in range(self.max_retries):
            try:
                response = self.session.get(
                    url, 
                    params=params, 
                    timeout=self.timeout,
                    verify=True
                )
                
                if len(response.content) > 10 * 1024 * 1024:
                    raise ValueError("响应数据过大")
                
                response.raise_for_status()
                
                data = response.json()
                
                if not isinstance(data, dict):
                    raise ValueError("API返回无效数据格式")
                
                if not data.get('nodes') or not data.get('edges'):
                    self.failed_projects.append(project)
                    return [], []
                
                project_short = os.path.basename(project)
                project_short = re.sub(r'[^\w\-]', '', project_short)
                
                nodes = []
                for dev_data in data.get('nodes', []):
                    if isinstance(dev_data, list) and len(dev_data) >= 2:
                        dev = str(dev_data[0])[:50]
                        try:
                            influence = float(dev_data[1])
                        except (ValueError, TypeError):
                            influence = 0.0
                        
                        nodes.append({
                            'project': project_short,
                            'developer': dev,
                            'influence': influence,
                            'fetch_date': datetime.now().strftime('%Y-%m-%d'),
                            'period_start': start_date,
                            'period_end': end_date
                        })
                
                edges = []
                for edge_data in data.get('edges', []):
                    if isinstance(edge_data, list) and len(edge_data) >= 3:
                        dev1 = str(edge_data[0])[:50]
                        dev2 = str(edge_data[1])[:50]
                        try:
                            weight = float(edge_data[2])
                        except (ValueError, TypeError):
                            weight = 0.0
                        
                        edges.append({
                            'project': project_short,
                            'developer1': dev1,
                            'developer2': dev2,
                            'collab_weight': weight,
                            'fetch_date': datetime.now().strftime('%Y-%m-%d'),
                            'period_start': start_date,
                            'period_end': end_date
                        })
                
                safe_filename = f"{project_short}_{hashlib.sha256(project.encode()).hexdigest()[:8]}"
                if start_date and end_date:
                    safe_filename += f"_{start_date}_{end_date}"
                
                json_path = self.data_dir / f"{safe_filename}.json"
                
                with open(json_path, 'w', encoding='utf-8') as f:
                    json.dump(data, f, ensure_ascii=False, indent=2)
                
                os.chmod(json_path, 0o600)
                
                return nodes, edges
                
            except requests.exceptions.Timeout:
                if attempt == self.max_retries - 1:
                    self.failed_projects.append(project)
                    return [], []
                time.sleep(2 ** attempt)
                
            except requests.exceptions.HTTPError as e:
                if e.response.status_code in [401, 403]:
                    self.failed_projects.append(project)
                    return [], []
                elif attempt == self.max_retries - 1:
                    self.failed_projects.append(project)
                    return [], []
                time.sleep(2 ** attempt)
                
            except ValueError as e:
                self.failed_projects.append(project)
                return [], []
                
            except Exception as e:
                if attempt == self.max_retries - 1:
                    self.failed_projects.append(project)
                    return [], []
                time.sleep(2 ** attempt)
        
        return [], []
    
    def fetch_temporal_data(self, project, months=12):
        end_date = datetime.now()
        all_nodes, all_edges = [], []
        
        for i in range(months):
            month_end = end_date - timedelta(days=i * 30)
            month_start = month_end - timedelta(days=30)
            
            start_str = month_start.strftime('%Y-%m-%d')
            end_str = month_end.strftime('%Y-%m-%d')
            
            nodes, edges = self.fetch_developer_network(
                project, start_str, end_str
            )
            
            for node in nodes:
                node['month'] = month_start.strftime('%Y-%m')
            for edge in edges:
                edge['month'] = month_start.strftime('%Y-%m')
            
            all_nodes.extend(nodes)
            all_edges.extend(edges)
            
            time.sleep(1.5)
        
        return all_nodes, all_edges
    
    def fetch_all_projects(self, temporal=False, months=6):
        all_nodes = []
        all_edges = []
        
        for project in self.projects:
            print(f"[FETCH] 获取项目: {project}")
            if temporal:
                nodes, edges = self.fetch_temporal_data(project, months)
            else:
                nodes, edges = self.fetch_developer_network(project)
            
            if nodes and edges:
                all_nodes.extend(nodes)
                all_edges.extend(edges)
                print(f"[SUCCESS] {project}: {len(nodes)}节点, {len(edges)}边")
            else:
                print(f"[WARNING] {project}: 无数据或获取失败")
            
            time.sleep(2)
        
        if all_nodes or all_edges:
            node_path, edge_path = self._save_to_csv(all_nodes, all_edges)
            print(f"[SAVE] 节点数据保存到: {node_path}")
            print(f"[SAVE] 边数据保存到: {edge_path}")
            
        return all_nodes, all_edges
    
    def _save_to_csv(self, nodes, edges):
        node_path = None
        edge_path = None
        
        if nodes:
            df_nodes = pd.DataFrame(nodes)
            for col in ['project', 'developer']:
                if col in df_nodes.columns:
                    df_nodes[col] = df_nodes[col].astype(str).str[:100]
            
            df_nodes = df_nodes.sort_values('fetch_date').drop_duplicates(
                subset=['project', 'developer', 'period_start', 'period_end'],
                keep='last'
            )
            
            # 保存完整数据
            full_node_path = self.data_dir / 'developer_nodes_full.csv'
            df_nodes.to_csv(full_node_path, index=False, encoding='utf-8')
            os.chmod(full_node_path, 0o600)
            node_path = full_node_path
            
            # 也保存带时间戳的版本用于备份
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            backup_node_path = self.data_dir / f'developer_nodes_{timestamp}.csv'
            df_nodes.to_csv(backup_node_path, index=False, encoding='utf-8')
        
        if edges:
            df_edges = pd.DataFrame(edges)
            for col in ['project', 'developer1', 'developer2']:
                if col in df_edges.columns:
                    df_edges[col] = df_edges[col].astype(str).str[:100]
            
            df_edges = df_edges.sort_values('fetch_date').drop_duplicates(
                subset=['project', 'developer1', 'developer2', 'period_start', 'period_end'],
                keep='last'
            )
            
            # 保存完整数据
            full_edge_path = self.data_dir / 'developer_edges_full.csv'
            df_edges.to_csv(full_edge_path, index=False, encoding='utf-8')
            os.chmod(full_edge_path, 0o600)
            edge_path = full_edge_path
            
            # 也保存带时间戳的版本用于备份
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            backup_edge_path = self.data_dir / f'developer_edges_{timestamp}.csv'
            df_edges.to_csv(backup_edge_path, index=False, encoding='utf-8')
        
        return node_path, edge_path

def create_config():
    import getpass
    from pathlib import Path
    
    config_dir = Path('.')
    config_path = config_dir / 'config.yaml'
    
    if config_path.exists():
        if os.stat(config_path).st_mode & 0o777 != 0o600:
            os.chmod(config_path, 0o600)
    
    api_base_url = os.getenv('API_BASE_URL', 'https://oss.x-lab.info/open_digger')
    
    config_yaml = f"""
api:
  base_url: "{api_base_url}"
  
projects:
  - "vuejs/vue"
  - "python/cpython"
  - "microsoft/vscode"

paths:
  raw_data: "data/raw"
  processed_data: "data/processed"

security:
  timeout: 30
  max_retries: 3
  max_file_size_mb: 10

analysis:
  temporal_months: 6
  min_collab_weight: 0.1
  top_n_developers: 50

visualization:
  default_project: "vue"
  color_palette: "Set2"
"""
    
    with open(config_path, 'w', encoding='utf-8') as f:
        f.write(config_yaml)
    
    os.chmod(config_path, 0o600)
    print(f"[CONFIG] 配置文件已创建: {config_path}")

if __name__ == "__main__":
    print("="*60)
    print("数据获取器启动")
    print("="*60)
    
    create_config()
    
    try:
        fetcher = DataFetcher()
        
        print("\n[TEST] 测试单个项目...")
        test_project = "vuejs/vue"
        nodes, edges = fetcher.fetch_developer_network(test_project)
        
        if nodes and edges:
            print(f"[TEST SUCCESS] {test_project}: {len(nodes)}节点, {len(edges)}边")
            
            print("\n[FETCH] 获取所有项目数据...")
            nodes, edges = fetcher.fetch_all_projects(temporal=False)
            
            if nodes and edges:
                print(f"\n[SUCCESS] 总计获取: {len(nodes)}节点, {len(edges)}边")
                print("数据文件保存为:")
                print("  - data/raw/developer_nodes_full.csv")
                print("  - data/raw/developer_edges_full.csv")
            else:
                print("\n[WARNING] 未获取到任何数据")
        else:
            print(f"\n[ERROR] 测试项目 {test_project} 获取失败")
            
    except Exception as e:
        import traceback
        print(f"[ERROR] 程序异常: {str(e)}")
        traceback.print_exc()