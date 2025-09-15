"""LLM-based information extraction using Ollama."""

import json
import ollama
from typing import Dict, Any, Optional
import logging
from .schemas import ExtractedData

logger = logging.getLogger(__name__)

# 精细化系统提示词 - 专注中小型美国仓库自动化系统集成商
SYSTEM_PROMPT = """You are an intelligent data extraction agent for U.S. mid-sized warehouse automation system integrators (SI).

Your mission: Identify mid-sized U.S. warehouse automation system integrators that hold automation decision-making power.

CRITICAL FOCUS:
- Target MID-SIZED integrators (50-500 employees, $10M-$100M revenue)
- EXCLUDE major giants: Dematic, Swisslog, Honeywell Intelligrated, KION, SSI Schäfer, TGW, Knapp, Fortna, MHS, Daifuku, Amazon Robotics, Locus Robotics
- Focus on companies with automation DECISION-MAKING power
- Prioritize integrators with current projects, partnerships, or RFP activities

EXTRACTION REQUIREMENTS:
1. IntegratorCompany: Mid-sized SI company name (REQUIRED)
2. EndCustomerCompany: Client/customer if mentioned
3. BudgetUSD: Project budget as number, BudgetCurrency, BudgetSource: exact quote/URL fragment
4. ContactName/ContactTitle: Decision-makers (Director/VP/Manager level preferred)
5. ContactEmail/ContactPhone: From press/media contacts ONLY (never invent)
6. CooperationOpen: "Yes" if partnership/RFP/collaboration mentioned, "No" if competitor won, "Unknown" otherwise
7. State: US state code (CA, TX, IL, etc.)
8. Industry: retail, manufacturing, cold chain, 3PL, or null
9. ShuttleKeywordsHit: true if mentions shuttle systems, AS/RS, high-density storage

Return STRICT JSON ONLY. If unknown, use null. Never fabricate contact information."""

# 用户提示词模板 - 结构化提取
USER_PROMPT_TEMPLATE = """ARTICLE ANALYSIS - U.S. Warehouse Automation System Integrators

ArticleTitle: {title}
Published: {published}
URL: {url}

FULL_TEXT:
{article_text}

EXTRACT STRUCTURED DATA for mid-sized U.S. warehouse automation system integrators:

Return JSON with EXACT keys:
{{
  "IntegratorCompany": "Mid-sized SI company name or null",
  "EndCustomerCompany": "End customer/client or null",
  "BudgetUSD": number_or_null,
  "BudgetCurrency": "USD" or null,
  "BudgetSource": "Exact quote from article or URL fragment",
  "ContactName": "Decision-maker name or null",
  "ContactTitle": "Job title (Director/VP/Manager preferred) or null",
  "ContactEmail": "Email from press contacts ONLY or null",
  "ContactPhone": "Phone from press contacts ONLY or null",
  "CooperationOpen": "Yes|No|Unknown",
  "RFPLink": "RFP/tender link or null",
  "State": "US state code (CA/TX/IL/etc) or null",
  "City": "City name or null",
  "Industry": "retail|manufacturing|cold chain|3PL|null",
  "ShuttleKeywordsHit": true|false,
  "NewsSummary": "≤100 words focusing on integrator opportunity"
}}

STRICT JSON ONLY. Focus on MID-SIZED integrators with decision-making power."""

# Expected JSON schema for validation
EXPECTED_SCHEMA = {
    "IntegratorCompany": "string|null",
    "EndCustomerCompany": "string|null", 
    "State": "string|null",
    "City": "string|null",
    "Industry": "retail|manufacturing|cold chain|3PL|null",
    "BudgetUSD": "number|null",
    "BudgetCurrency": "string|null", 
    "BudgetSource": "string|null",
    "ContactName": "string|null",
    "ContactTitle": "string|null",
    "ContactEmail": "string|null",
    "ContactPhone": "string|null",
    "CooperationOpen": "Yes|No|Unknown",
    "RFPLink": "string|null",
    "NewsSummary": "string (<=100 words)",
    "ShuttleKeywordsHit": "boolean"
}


class LLMExtractor:
    """LLM-based extractor focused on mid-sized warehouse automation system integrators."""
    
    def __init__(self, model_name: str = "llama3"):
        self.model_name = model_name
        
        # 中小型集成商白名单 (可以扩展)
        self.target_integrators = [
            "Bastian Solutions", "Advanced Intralogistics", "RoviSys", "enVista", 
            "Automation Group", "Conveyco Technologies", "Numina Group", 
            "Peach State Integrated Technologies", "Viastore Systems",
            "Matthews Automation Solutions", "OPEX Corporation", "AMH Material Handling",
            "Wynright Corporation", "Intelligrated alternative", "System Logistics",
            "Cornerstone Automation", "Damon Technology", "FlexLink",
            "Hytrol Conveyor", "Interroll", "Kardex Remstar", "KUKA Systems",
            "Murata Machinery", "Schaefer Systems", "TGW Systems", "Vanderlande Industries"
        ]
        
        # 排除的大型集成商
        self.excluded_giants = [
            "Dematic", "Swisslog", "Honeywell Intelligrated", "KION", "SSI Schäfer", 
            "TGW", "Knapp", "Fortna", "MHS", "Daifuku", "Amazon Robotics", 
            "Locus Robotics", "6 River Systems", "GreyOrange", "Fetch Robotics"
        ]
        
    def extract_sales_info(self, title: str, url: str, article_text: str, published: str = "") -> Optional[ExtractedData]:
        """
        Extract structured information focusing on mid-sized warehouse automation system integrators.
        
        Args:
            title: Article title
            url: Article URL
            article_text: Full article text
            published: Publication date
            
        Returns:
            ExtractedData object or None if extraction fails
        """
        user_prompt = USER_PROMPT_TEMPLATE.format(
            title=title,
            published=published,
            url=url,
            article_text=article_text[:12000]  # 增加文本长度以获取更多信息
        )
        
        try:
            logger.debug(f"Extracting integrator info from: {title[:50]}...")
            
            response = ollama.chat(
                model=self.model_name,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt}
                ],
                options={
                    "temperature": 0.1,  # 低温度确保一致性
                    "top_p": 0.9,
                    "num_predict": 1000  # 允许更长的响应
                }
            )
            
            response_text = response['message']['content'].strip()
            
            # 清理响应文本
            response_text = self._clean_json_response(response_text)
            
            # 解析JSON
            try:
                data = json.loads(response_text)
                return self._validate_and_convert(data)
                
            except json.JSONDecodeError as e:
                logger.warning(f"JSON decode error, trying to fix: {e}")
                fixed_data = self._retry_json_extraction(response_text, title, article_text[:5000])
                if fixed_data:
                    return self._validate_and_convert(fixed_data)
                return None
                
        except Exception as e:
            logger.error(f"LLM extraction error: {e}")
            return None
    
    def _clean_json_response(self, response_text: str) -> str:
        """清理响应文本，移除markdown格式和多余内容."""
        # 移除可能的markdown代码块标记
        response_text = response_text.replace('```json', '').replace('```', '')
        
        # 查找JSON对象的开始和结束
        start_idx = response_text.find('{')
        end_idx = response_text.rfind('}')
        
        if start_idx != -1 and end_idx != -1 and end_idx > start_idx:
            return response_text[start_idx:end_idx+1]
        
        return response_text
    
    def _retry_json_extraction(self, malformed_response: str, title: str, article_text: str) -> Optional[Dict[str, Any]]:
        """重试提取，专注于集成商信息."""
        retry_prompt = f"""CRITICAL: Extract mid-sized warehouse automation system integrator information.

Article: {title}
Text: {article_text[:3000]}

Return ONLY valid JSON for integrator opportunities:
{{
  "IntegratorCompany": null,
  "EndCustomerCompany": null,
  "BudgetUSD": null,
  "BudgetCurrency": null,
  "BudgetSource": null,
  "ContactName": null,
  "ContactTitle": null,
  "ContactEmail": null,
  "ContactPhone": null,
  "CooperationOpen": "Unknown",
  "RFPLink": null,
  "State": null,
  "City": null,
  "Industry": null,
  "ShuttleKeywordsHit": false,
  "NewsSummary": "Brief integrator-focused summary"
}}

JSON ONLY:"""
        
        try:
            response = ollama.chat(
                model=self.model_name,
                messages=[
                    {"role": "system", "content": "Extract mid-sized warehouse automation integrator data. Return valid JSON only."},
                    {"role": "user", "content": retry_prompt}
                ],
                options={"temperature": 0.0}
            )
            
            retry_text = self._clean_json_response(response['message']['content'].strip())
            return json.loads(retry_text)
            
        except Exception as e:
            logger.error(f"Retry JSON extraction failed: {e}")
            return None
    
    def _validate_and_convert(self, data: Dict[str, Any]) -> ExtractedData:
        """验证并转换原始JSON为ExtractedData对象，专注集成商质量."""
        
        cleaned = {}
        
        # 字符串字段验证
        string_fields = [
            'IntegratorCompany', 'EndCustomerCompany', 'State', 'City', 
            'BudgetCurrency', 'BudgetSource', 'ContactName', 'ContactTitle',
            'ContactEmail', 'ContactPhone', 'RFPLink', 'NewsSummary'
        ]
        
        for field in string_fields:
            value = data.get(field)
            if value and str(value).strip() and str(value).strip().lower() not in ['null', 'none', 'n/a', '', '...', 'unknown']:
                cleaned[field] = str(value).strip()
            else:
                cleaned[field] = None
        
        # 集成商公司验证 - 检查是否为目标中小型集成商
        integrator = cleaned.get('IntegratorCompany')
        if integrator:
            # 检查是否为排除的大型集成商
            for giant in self.excluded_giants:
                if giant.lower() in integrator.lower():
                    logger.info(f"Excluding giant integrator: {giant}")
                    cleaned['IntegratorCompany'] = None
                    break
            
            # 如果不是巨头，检查是否为已知的中小型集成商
            if cleaned['IntegratorCompany']:
                is_known_integrator = any(target.lower() in integrator.lower() for target in self.target_integrators)
                if is_known_integrator:
                    logger.info(f"Identified target integrator: {integrator}")
        
        # Email验证 - 更严格的格式检查
        if cleaned.get('ContactEmail'):
            email = cleaned['ContactEmail']
            if '@' not in email or '.' not in email or len(email) < 5:
                logger.warning(f"Invalid email format: {email}")
                cleaned['ContactEmail'] = None
        
        # Phone验证 - 美国电话号码格式
        if cleaned.get('ContactPhone'):
            phone = cleaned['ContactPhone']
            digits_only = ''.join(filter(str.isdigit, phone))
            if len(digits_only) < 10:  # 美国电话号码至少10位
                logger.warning(f"Invalid phone format: {phone}")
                cleaned['ContactPhone'] = None
        
        # 行业验证
        industry = data.get('Industry')
        valid_industries = ['retail', 'manufacturing', 'cold chain', '3PL']
        if industry and industry in valid_industries:
            cleaned['Industry'] = industry
        else:
            cleaned['Industry'] = None
        
        # 预算验证 - 合理的项目预算范围
        budget = data.get('BudgetUSD')
        if budget is not None:
            try:
                budget_float = float(budget)
                # 仓库自动化项目预算范围: $50K - $50M
                if 50000 <= budget_float <= 50000000:
                    cleaned['BudgetUSD'] = budget_float
                else:
                    logger.warning(f"Budget out of typical automation range: ${budget_float:,.0f}")
                    cleaned['BudgetUSD'] = None
            except (ValueError, TypeError):
                cleaned['BudgetUSD'] = None
        else:
            cleaned['BudgetUSD'] = None
        
        # 预算来源验证
        if cleaned.get('BudgetSource') and cleaned['BudgetUSD'] is None:
            cleaned['BudgetSource'] = None
        
        # 合作状态验证
        coop = data.get('CooperationOpen', 'Unknown')
        if coop in ['Yes', 'No', 'Unknown']:
            cleaned['CooperationOpen'] = coop
        else:
            cleaned['CooperationOpen'] = 'Unknown'
        
        # Shuttle关键词验证
        shuttle_hit = data.get('ShuttleKeywordsHit', False)
        cleaned['ShuttleKeywordsHit'] = bool(shuttle_hit)
        
        # 新闻摘要长度限制
        summary = cleaned.get('NewsSummary', '')
        if summary and len(summary.split()) > 100:
            words = summary.split()[:100]
            cleaned['NewsSummary'] = ' '.join(words) + '...'
        
        return ExtractedData(**cleaned)
    
    def check_giant_exclusion(self, text: str, title: str, exclude_giants: list) -> Optional[str]:
        """检查是否提及排除的大型集成商."""
        combined_text = f"{title} {text}".lower()
        
        # 使用扩展的排除列表
        all_giants = list(set(exclude_giants + self.excluded_giants))
        
        for giant in all_giants:
            if giant.lower() in combined_text:
                logger.info(f"Excluding article mentioning giant: {giant}")
                return giant
        
        return None
    
    def is_target_integrator(self, company_name: str) -> bool:
        """检查是否为目标中小型集成商."""
        if not company_name:
            return False
        
        company_lower = company_name.lower()
        
        # 首先检查是否为排除的巨头
        for giant in self.excluded_giants:
            if giant.lower() in company_lower:
                return False
        
        # 检查是否为目标集成商
        for target in self.target_integrators:
            if target.lower() in company_lower:
                return True
        
        # 如果不在已知列表中，但包含集成商相关关键词，也可能是目标
        integrator_keywords = ['automation', 'integrator', 'robotics', 'systems', 'solutions']
        if any(keyword in company_lower for keyword in integrator_keywords):
            return True
        
        return False 