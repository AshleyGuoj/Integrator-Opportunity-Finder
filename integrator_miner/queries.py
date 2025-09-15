"""Query building and management."""

from typing import List, Dict, Any


def build_geo_industry_queries(states: List[str], industries: List[str]) -> List[str]:
    """Build geographic and industry-based queries focused on integrator dynamics."""
    queries = []
    
    # 集成商项目动态查询（避免新建仓库，聚焦集成商参与项目）
    for state in states:
        queries.extend([
            f"system integrator warehouse automation project {state} 2025",
            f"robotics system integrator partnership {state} 2025",
            f"mid-sized warehouse automation integrator project {state}",
            f"local warehouse automation system integrator partnership {state}"
        ])
        
        # 行业特定的集成商查询
        for industry in industries:
            if industry == "3PL":
                queries.append(f"{industry} warehouse automation integrator partnership {state} 2025")
            else:
                queries.append(f"{industry} warehouse automation system integrator {state} 2025")
    
    return queries


def add_exclude_keywords_to_query(query: str, exclude_keywords: List[str] = None) -> str:
    """Add exclusion keywords to search query using Google search operators."""
    if not exclude_keywords:
        return query
    
    # Add negative keywords using Google search minus operator
    exclude_terms = " ".join([f"-\"{keyword}\"" for keyword in exclude_keywords])
    return f"{query} {exclude_terms}"


def get_queries_for_mode(mode: str, query_sets: Dict[str, List[str]], states: List[str], industries: List[str], exclude_keywords: List[str] = None) -> List[str]:
    """Get optimized queries based on execution mode with exclusion keywords."""
    if mode in ["CA", "TX", "IL"]:
        # 州特定的集成商项目查询 - 使用配置文件中的geo_industry查询
        state_queries = []
        
        # 从配置文件获取州特定查询
        for query in query_sets.get("geo_industry", []):
            if mode in query:
                # 添加排除关键词
                optimized_query = add_exclude_keywords_to_query(query, exclude_keywords)
                state_queries.append(optimized_query)
        
        return state_queries
    
    elif mode == "SWEEPER":
        # 合并合作项目和公司名单驱动查询
        sweeper_queries = []
        
        # 合作/项目信号词查询
        for query in query_sets.get("coop_project", []):
            optimized_query = add_exclude_keywords_to_query(query, exclude_keywords)
            sweeper_queries.append(optimized_query)
        
        # 公司名单驱动查询（这些不需要排除关键词，因为是特定公司搜索）
        sweeper_queries.extend(query_sets.get("list_driven", []))
        
        return sweeper_queries
    
    else:
        raise ValueError(f"Unknown mode: {mode}. Use CA, TX, IL, or SWEEPER")


def expand_query_templates(queries: List[str], states: List[str], industries: List[str]) -> List[str]:
    """Expand query templates with state and industry placeholders."""
    expanded = []
    
    for query in queries:
        if "{state}" in query and "{industry}" in query:
            # Expand state × industry combinations
            for state in states:
                for industry in industries:
                    expanded.append(query.format(state=state, industry=industry))
        elif "{state}" in query:
            # Expand state combinations
            for state in states:
                expanded.append(query.format(state=state))
        elif "{industry}" in query:
            # Expand industry combinations  
            for industry in industries:
                expanded.append(query.format(industry=industry))
        else:
            # No placeholders, use as-is
            expanded.append(query)
    
    return expanded


def get_company_driven_queries(target_companies: List[str], states: List[str] = None, year: str = "2025") -> List[str]:
    """Generate company-specific queries for targeted integrator tracking."""
    queries = []
    
    for company in target_companies:
        # 基础公司查询
        queries.extend([
            f"{company} awarded contract {year}",
            f"{company} warehouse automation project {year}",
            f"{company} robotics partnership {year}",
            f"{company} automation contract {year}"
        ])
        
        # 如果提供了州信息，添加地理特定查询
        if states:
            for state in states:
                queries.extend([
                    f"{company} warehouse automation {state}",
                    f"{company} robotics project {state} {year}"
                ])
    
    return queries


def get_decision_maker_queries(states: List[str] = None, year: str = "2025") -> List[str]:
    """Generate queries targeting decision makers and collaboration signals."""
    base_queries = [
        f"integration director warehouse automation {year}",
        f"robotics system integrator collaboration news",
        f"automation project awarded to integrator {year}",
        f"warehouse automation system integrator partnership",
        f"robotics integration project tender {year}",
        f"automation system integrator RFP response"
    ]
    
    if states:
        # 添加州特定的决策者查询
        for state in states:
            base_queries.extend([
                f"warehouse automation director {state} {year}",
                f"robotics integration manager {state}"
            ])
    
    return base_queries 