"""
count_skills.py

Reads normalized job postings (the output of scrape_ats_postings.py) and
counts how often each skill in the taxonomy below is mentioned, broken
out by role category (Data Analyst / Data Scientist / Data Engineer /
Analytics Engineer / ML Engineer).
"""

from __future__ import annotations

import csv
import json
import re
from collections import defaultdict
from html.parser import HTMLParser

INPUT_PATH = "0 JobPostings/postings_raw.json"
CSV_OUTPUT_PATH = "0 JobPostings/skill_counts.csv"
JSON_OUTPUT_PATH = "0 JobPostings/skill_counts.json"


# ---------------------------------------------------------------------------
# HTML stripping — no external dependencies (no bs4 needed)
# ---------------------------------------------------------------------------

class _TextExtractor(HTMLParser):
    # Pulls plain text out of an HTML job description

    def __init__(self):
        super().__init__()
        self._chunks: list[str] = []

    def handle_data(self, data):
        self._chunks.append(data)

    def get_text(self) -> str:
        return " ".join(self._chunks)


def strip_html(raw_html: str) -> str:
    """
    Convert an HTML (or already-plain-text) job description into plain
    text for skill matching. Falls back to a crude regex tag-strip if
    the HTML is malformed enough to choke the parser, rather than
    crashing the whole run over one bad posting.
    """
    if not raw_html:
        return ""
    parser = _TextExtractor()
    try:
        parser.feed(raw_html)
    except Exception:
        return re.sub(r"<[^>]+>", " ", raw_html)
    return parser.get_text()


# ---------------------------------------------------------------------------
# Role classification
# ---------------------------------------------------------------------------

ROLE_RULES: list[tuple[str, str]] = [
    # Most specific / compound titles first: "analytics engineer" has to be
    # checked before "data analytics" and "data engineer", or a title like
    # "Data Analytics Engineer" (which contains both "data analytics" and
    # "analytics engineer" as substrings) would get misfiled as Data Analyst.
    ("analytics engineer", "Analytics Engineer"),
    ("machine learning engineer", "ML Engineer"),
    ("ml engineer", "ML Engineer"),
    ("machine learning scientist", "Data Scientist"),
    ("machine learning science", "Data Scientist"),
    ("mlops engineer", "Data Engineer"),
    ("data platform engineer", "Data Engineer"),
    ("data infrastructure engineer", "Data Engineer"),
    ("etl developer", "Data Engineer"),
    ("data architect", "Data Architect"),
    ("data engineering", "Data Engineer"),
    ("data engineer", "Data Engineer"),
    ("business intelligence", "Data Analyst"),
    ("bi analyst", "Data Analyst"),
    ("reporting analyst", "Data Analyst"),
    ("insights analyst", "Data Analyst"),
    ("marketing analyst", "Data Analyst"),
    ("data analytics", "Data Analyst"),
    ("data analyst", "Data Analyst"),
    ("data science", "Data Scientist"),
    ("data scientist", "Data Scientist"),
    ("data viz", "Data Analyst"), # Because it's just a kinda basic data role. I'm being very broad
    ("data visualization", "Data Analyst"),
    ("data visualizations", "Data Analyst"), 
    ("data & analytics", "Data Analyst"),
    ("ai scientist", "Data Scientist"),
    ("ai science", "Data Scientist"),
    ("ai engineer", "ML Engineer")
]


def classify_role(title: str) -> str:
    title_lower = title.lower()
    for keyword, role in ROLE_RULES:
        if keyword in title_lower:
            return role
    return "Unclassified"


# ---------------------------------------------------------------------------
# Skill taxonomy
# ---------------------------------------------------------------------------
# Each entry has a canonical display name, one or more regex patterns to
# match it in posting text, and a high_risk flag.
#
# high_risk = True means the term is a common English word, a short
# acronym, or a generic phrase that's likely to produce false positives
# ("R", "Slate", "API", "Git"). These are still counted, but shouldn't be
# considered precise

def _p(*words: str) -> list[str]:

    #Build simple case-insensitive whole-word/phrase regex patterns
    return [r"\b" + re.escape(w) + r"\b" for w in words]


SKILLS: list[dict] = [
    # --- Programming / query languages ---
    {"name": "SQL", "patterns": _p("SQL"), "high_risk": False},
    {"name": "T-SQL", "patterns": _p("T-SQL"), "high_risk": False},
    {"name": "NoSQL", "patterns": _p("NoSQL"), "high_risk": False},
    {"name": "Python", "patterns": _p("Python"), "high_risk": False},
    {
        "name": "R",
        "patterns": [r"\bR\b(?!\s*&\s*D)"],
        "high_risk": True,  # Literally just the letter R
    },
    {"name": "Scala", "patterns": _p("Scala"), "high_risk": False},
    {"name": "Java", "patterns": _p("Java"), "high_risk": True},  # pretty basic word
    {"name": "JavaScript", "patterns": _p("JavaScript"), "high_risk": False},
    {"name": "TypeScript", "patterns": _p("TypeScript"), "high_risk": False},
    {"name": "C++", "patterns": [r"\bC\+\+"], "high_risk": False},
    {"name": "C#", "patterns": [r"\bC#(?![A-Za-z0-9])"], "high_risk": True},
    {"name": "VBA", "patterns": _p("VBA"), "high_risk": False},
    {"name": "VBScript", "patterns": _p("VBScript"), "high_risk": False},
    {"name": "PowerShell", "patterns": _p("PowerShell"), "high_risk": False},
    {"name": "KQL", "patterns": _p("KQL"), "high_risk": True},  # general short acronym
    {"name": "SPARQL", "patterns": _p("SPARQL"), "high_risk": False},
    {"name": "Regex", "patterns": _p("Regex", "RegEx", "RegEz"), "high_risk": False},
    {"name": "Power Query M", "patterns": _p("M language", "Power Query M"), "high_risk": False},
    {"name": "HTML", "patterns": _p("HTML"), "high_risk": False},
    {"name": "CSS", "patterns": _p("CSS"), "high_risk": False},

    # --- Cloud platforms / services ---
    {"name": "AWS", "patterns": _p("AWS", "Amazon Web Services"), "high_risk": False},
    {"name": "Amazon S3", "patterns": _p("Amazon S3", "AWS S3"), "high_risk": False},
    {"name": "Azure", "patterns": _p("Azure", "Microsoft Azure"), "high_risk": False},
    {"name": "Google Cloud Platform", "patterns": _p("GCP", "Google Cloud Platform", "Google Cloud"), "high_risk": False},
    {"name": "Azure Data Factory", "patterns": _p("Azure Data Factory", "ADF", "Data Factory"), "high_risk": False},
    {"name": "Azure Functions", "patterns": _p("Azure Functions"), "high_risk": False},
    {"name": "Azure ML", "patterns": _p("Azure ML", "Azure Machine Learning"), "high_risk": False},
    {"name": "Azure OpenAI", "patterns": _p("Azure OpenAI"), "high_risk": False},
    {"name": "Azure Cognitive Search", "patterns": _p("Azure Cognitive Search"), "high_risk": False},
    {"name": "Azure Transcription Services", "patterns": _p("Azure Transcription Services"), "high_risk": False},
    {"name": "Azure Synapse", "patterns": _p("Synapse", "Azure Synapse"), "high_risk": True},  # "Synapse" alone is a neuroscience term
    {"name": "Azure Data Lake", "patterns": _p("Azure Data Lake"), "high_risk": False},
    {"name": "Microsoft Fabric", "patterns": _p("Microsoft Fabric"), "high_risk": False},
    {"name": "OneLake", "patterns": _p("OneLake"), "high_risk": False},
    {"name": "Vertex AI", "patterns": _p("Vertex AI"), "high_risk": False},
    {"name": "Amazon SageMaker", "patterns": _p("SageMaker", "Amazon SageMaker", "AWS Sagemaker"), "high_risk": False},
    {"name": "Prefect", "patterns": _p("Prefect"), "high_risk": True},

    # --- Data warehouses / databases ---
    {"name": "Snowflake", "patterns": _p("Snowflake"), "high_risk": False},
    {"name": "BigQuery", "patterns": _p("BigQuery"), "high_risk": False},
    {"name": "Databricks", "patterns": _p("Databricks"), "high_risk": False},
    {"name": "SQL Server", "patterns": _p("SQL Server", "SQLServer", "MS SQL Server"), "high_risk": False},
    {"name": "PostgreSQL", "patterns": _p("Postgres", "PostgreSQL"), "high_risk": False},
    {"name": "Teradata", "patterns": _p("Teradata"), "high_risk": False},
    {"name": "Oracle", "patterns": _p("Oracle"), "high_risk": False},
    {"name": "SAP HANA", "patterns": _p("HANA", "SAP HANA"), "high_risk": True},  # "Hana" is also a common name
    {"name": "MongoDB", "patterns": _p("MongoDB"), "high_risk": False},
    {"name": "Cassandra", "patterns": _p("Cassandra"), "high_risk": True},  # also a common first name
    {"name": "HBase", "patterns": _p("HBase"), "high_risk": False},
    {"name": "Hive", "patterns": _p("Apache Hive", "Hive"), "high_risk": True},  # common English word
    {"name": "Hex", "patterns": _p("Hex"), "high_risk": True}, # also a common English word
    {"name": "Cosmos DB", "patterns": _p("Cosmos DB", "CosmosDB"), "high_risk": False},
    {"name": "Elasticsearch", "patterns": _p("Elasticsearch"), "high_risk": False},
    {"name": "OpenSearch", "patterns": _p("OpenSearch"), "high_risk": False},
    {"name": "SQLite", "patterns": _p("SQLite"), "high_risk": False},
    {"name": "RDBMS", "patterns": _p("RDBMS"), "high_risk": True},  # generic term
    {"name": "NoSQL", "patterns": _p("NoSQL"), "high_risk": False},
    {"name": "Vector databases", "patterns": _p("vector database", "vector databases", "vector db"), "high_risk": False},
    {"name": "Pinecone", "patterns": _p("Pinecone"), "high_risk": False},
    {"name": "Weaviate", "patterns": _p("Weaviate"), "high_risk": False},
    {"name": "Chroma", "patterns": _p("Chroma", "ChromaDB"), "high_risk": True},  # "chroma" is used generically in design contexts
    {"name": "FAISS", "patterns": _p("FAISS"), "high_risk": False},
    {"name": "Unity Catalog", "patterns": _p("Unity Catalog"), "high_risk": False},
    {"name": "Kafka", "patterns": _p("kafka"), "high_risk": False},
    {"name": "Flink", "patterns": _p("Flink"), "high_risk": False},

    # --- BI / visualization / reporting ---
    {"name": "Power BI", "patterns": _p("Power BI", "PowerBI"), "high_risk": False},
    {"name": "Power BI Desktop", "patterns": _p("Power BI Desktop"), "high_risk": False},
    {"name": "Power BI Service", "patterns": _p("Power BI Service"), "high_risk": False},
    {"name": "Tableau", "patterns": _p("Tableau"), "high_risk": False},
    {"name": "Looker", "patterns": _p("Looker"), "high_risk": False},
    {"name": "Qlik", "patterns": _p("Qlik", "QlikView", "Qlik Sense"), "high_risk": False},
    {"name": "Domo", "patterns": _p("Domo"), "high_risk": False},
    {"name": "Sigma BI", "patterns": _p("Sigma BI", "Sigma Computing"), "high_risk": False},
    {"name": "MicroStrategy", "patterns": _p("MicroStrategy"), "high_risk": False},
    {"name": "Spotfire", "patterns": _p("Spotfire"), "high_risk": False},
    {"name": "Omni", "patterns": [r"\bOmni\b(?!\s*(?:channel|present|potent))"], "high_risk": True},  # pretty common word/prefix
    {"name": "Grafana", "patterns": _p("Grafana"), "high_risk": False},
    {"name": "Kibana", "patterns": _p("Kibana"), "high_risk": False},
    {"name": "WebFOCUS", "patterns": _p("WebFOCUS"), "high_risk": False},
    {"name": "Crystal Reports", "patterns": _p("Crystal Reports"), "high_risk": False},
    {"name": "SSRS", "patterns": _p("SSRS"), "high_risk": False},
    {"name": "Lightdash", "patterns": _p("Lightdash"), "high_risk": False},
    {"name": "MetricFlow", "patterns": _p("MetricFlow"), "high_risk": False},
    {
        "name": "Genie",
        "patterns": _p("Databricks Genie", "Genie"),
        "high_risk": True,  # "Genie" will false-positive a lot
    },
    {"name": "DAX", "patterns": _p("DAX"), "high_risk": False},
    {"name": "Star Schema design", "patterns": _p("star schema"), "high_risk": False},
    {"name": "Semantic layer", "patterns": _p("semantic layer"), "high_risk": False},
    {"name": "Metrics layer", "patterns": _p("metrics layer"), "high_risk": False},
    {"name": "BI tools", "patterns": _p("BI tool", "BI tools", "business intelligence tool", "business intelligence tools"), "high_risk": True},

    # --- Microsoft ecosystem ---
    {"name": "Microsoft Excel", "patterns": _p("Excel"), "high_risk": False},
    {"name": "VLOOKUP", "patterns": _p("VLOOKUP", "VLOOKUPs"), "high_risk": False},
    {"name": "XLOOKUP", "patterns": _p("XLOOKUP", "XLOOKUPs"), "high_risk": False},
    {"name": "Microsoft Access", "patterns": _p("Microsoft Access", "MS Access"), "high_risk": False},
    {"name": "Microsoft Word", "patterns": _p("Microsoft Word", "MS Word"), "high_risk": False},
    {"name": "Microsoft PowerPoint", "patterns": _p("PowerPoint"), "high_risk": False},
    {"name": "Microsoft Outlook", "patterns": _p("Outlook"), "high_risk": False},
    {"name": "Microsoft Teams", "patterns": _p("Microsoft Teams", "MS Teams"), "high_risk": False},
    {"name": "Microsoft Office", "patterns": _p("Microsoft Office", "MS Office", "Microsoft Office Suite", "Microsoft Suite"), "high_risk": False},
    {"name": "Microsoft Visio", "patterns": _p("Visio", "Microsoft Visio"), "high_risk": False},
    {"name": "Microsoft Forms", "patterns": _p("Microsoft Forms"), "high_risk": False},
    {"name": "Microsoft Copilot", "patterns": _p("Copilot", "Microsoft Copilot"), "high_risk": True},  # "Copilot" alone is broad
    {"name": "Microsoft Dynamics", "patterns": _p("Microsoft Dynamics", "MS Dynamics", "Dynamics 365"), "high_risk": False},
    {"name": "Microsoft Dataverse", "patterns": _p("Microsoft Dataverse", "Dataverse"), "high_risk": False},
    {"name": "SharePoint", "patterns": _p("SharePoint"), "high_risk": False},
    {"name": "Power Automate", "patterns": _p("Power Automate"), "high_risk": False},
    {"name": "Power Query", "patterns": _p("Power Query"), "high_risk": False},
    {"name": "Power Apps", "patterns": _p("Power Apps", "PowerApps"), "high_risk": False},
    {"name": "Power Platform", "patterns": _p("Power Platform"), "high_risk": False},
    {"name": "Visual Studio Code", "patterns": _p("VS Code", "Visual Studio Code"), "high_risk": False},

    # --- ETL / data engineering / orchestration ---
    {"name": "ETL tools", "patterns": _p("ETL"), "high_risk": True},  # verrry generic term
    {"name": "Alteryx", "patterns": _p("Alteryx"), "high_risk": False},
    {"name": "Fivetran", "patterns": _p("Fivetran"), "high_risk": False},
    {"name": "Talend", "patterns": _p("Talend"), "high_risk": False},
    {"name": "Informatica", "patterns": _p("Informatica"), "high_risk": False},
    {"name": "Ab Initio", "patterns": _p("Ab Initio"), "high_risk": False},
    {"name": "Airflow", "patterns": _p("Airflow"), "high_risk": False},
    {"name": "Kafka", "patterns": _p("Kafka"), "high_risk": False},
    {"name": "RabbitMQ", "patterns": _p("RabbitMQ"), "high_risk": False},
    {"name": "Confluent", "patterns": _p("Confluent"), "high_risk": False},
    {"name": "Spark", "patterns": _p("Apache Spark", "PySpark", "Spark"), "high_risk": True},  # common word
    {"name": "Hadoop", "patterns": _p("Hadoop"), "high_risk": False},

    # --- ML / AI / LLM stack ---
    {"name": "PyTorch", "patterns": _p("PyTorch"), "high_risk": False},
    {"name": "BoTorch", "patterns": _p("BoTorch"), "high_risk": False},
    {"name": "Pyro", "patterns": _p("Pyro"), "high_risk": False},
    {"name": "TensorFlow", "patterns": _p("TensorFlow"), "high_risk": False},
    {"name": "scikit-learn", "patterns": _p("scikit-learn", "sklearn"), "high_risk": False},
    {"name": "NumPy", "patterns": _p("NumPy"), "high_risk": False},
    {"name": "Pandas", "patterns": [r"\bPandas\b"], "high_risk": True},
    {"name": "Matplotlib", "patterns": _p("Matplotlib"), "high_risk": False},
    {"name": "Seaborn", "patterns": _p("Seaborn"), "high_risk": False},
    {"name": "ggplot2", "patterns": _p("ggplot2", "GGplot", "ggplot"), "high_risk": False},
    {"name": "Jupyter Notebook", "patterns": _p("Jupyter notebook", "Jupyter", "JupyterLab"), "high_risk": False},
    {"name": "Anaconda", "patterns": _p("Anaconda"), "high_risk": False},
    {"name": "MATLAB", "patterns": _p("MATLAB"), "high_risk": False},
    {"name": "ML Libraries", "patterns": _p("ML libraries", "ML library", "machine learning libraries"), "high_risk": True},
    {"name": "Machine learning (general)", "patterns": _p("machine learning"), "high_risk": True},  # extremely broad
    {"name": "NLP", "patterns": _p("NLP", "natural language processing"), "high_risk": False},
    {"name": "Computer vision", "patterns": _p("computer vision"), "high_risk": False},
    {"name": "LLMs", "patterns": _p("LLM", "LLMs", "large language model", "large language models"), "high_risk": False},
    {"name": "RAG", "patterns": _p("RAG", "retrieval augmented generation", "retrieval-augmented generation"), "high_risk": True},
    {"name": "LangChain", "patterns": _p("LangChain"), "high_risk": False},
    {"name": "LangGraph", "patterns": _p("LangGraph"), "high_risk": False},
    {"name": "LlamaIndex", "patterns": _p("LlamaIndex"), "high_risk": False},
    {"name": "Semantic Kernel", "patterns": _p("Semantic Kernel"), "high_risk": False},
    {"name": "AutoGen", "patterns": _p("AutoGen"), "high_risk": False},
    {"name": "CrewAI", "patterns": _p("CrewAI"), "high_risk": False},
    {"name": "Agentic AI", "patterns": _p("Agentic AI"), "high_risk": False},
    {"name": "Hugging Face", "patterns": _p("Hugging Face"), "high_risk": False},
    {"name": "MLFlow", "patterns": _p("MLFlow", "MLflow"), "high_risk": False},
    {"name": "Kubeflow", "patterns": _p("Kubeflow"), "high_risk": False},
    {"name": "Decision Forests", "patterns": _p("Decision Forests"), "high_risk": False},
    {"name": "Naive Bayes", "patterns": _p("Naive Bayes"), "high_risk": False},
    {"name": "SVM", "patterns": _p("SVM"), "high_risk": True},  # short acronym, some ambiguity
    {"name": "kNN", "patterns": _p("kNN", "k-nearest neighbors"), "high_risk": False},
    {"name": "Weka", "patterns": _p("Weka"), "high_risk": False},
    {"name": "KNIME", "patterns": _p("KNIME"), "high_risk": False},
    {"name": "Ray", "patterns": _p("Ray"), "high_risk": True},  # common name/word
    {"name": "R Libraries", "patterns": _p("R libraries", "RLib", "R Lib"), "high_risk": True},

    # --- DevOps / dev tools / project mgmt ---
    {"name": "Docker", "patterns": _p("Docker"), "high_risk": False},
    {"name": "Kubernetes", "patterns": _p("Kubernetes", "K8s"), "high_risk": False},
    {"name": "Git", "patterns": [r"\bGit\b"], "high_risk": True},
    {"name": "GitHub", "patterns": _p("GitHub"), "high_risk": False},
    {"name": "svn", "patterns": [r"\bsvn\b"], "high_risk": False},
    {"name": "CI/CD", "patterns": [r"\bCI\s*/\s*CD\b"] + _p("continuous integration"), "high_risk": False},
    {"name": "DevOps", "patterns": _p("DevOps"), "high_risk": False},
    {"name": "IntelliJ", "patterns": _p("IntelliJ"), "high_risk": False},
    {"name": "Jira", "patterns": _p("Jira"), "high_risk": False},
    {"name": "Confluence", "patterns": _p("Confluence"), "high_risk": False},
    {"name": "Atlassian tools", "patterns": _p("Atlassian"), "high_risk": False},
    {"name": "Asana", "patterns": _p("Asana"), "high_risk": False},
    {"name": "Smartsheet", "patterns": _p("Smartsheet"), "high_risk": False},
    {"name": "Kanban", "patterns": _p("Kanban"), "high_risk": False},
    {"name": "Scrum", "patterns": _p("Scrum"), "high_risk": False},
    {"name": "Agile", "patterns": _p("Agile"), "high_risk": False},
    {"name": "Waterfall", "patterns": _p("Waterfall"), "high_risk": True},
    {"name": "APIs", "patterns": _p("API", "APIs"), "high_risk": True},
    {"name": "REST APIs", "patterns": _p("REST API", "REST APIs", "RESTful API"), "high_risk": False},
    {"name": "Websocket APIs", "patterns": _p("Websocket API", "Websocket APIs", "WebSocket"), "high_risk": False},
    {"name": "SIP", "patterns": _p("SIP"), "high_risk": True},  # pretty common word
    {"name": "JPA", "patterns": _p("JPA"), "high_risk": True},  # ambiguous acronym
    {"name": "Lucidchart", "patterns": _p("Lucidchart"), "high_risk": False},
    {"name": "Unix", "patterns": _p("Unix"), "high_risk": False},
    {"name": "Linux", "patterns": _p("Linux"), "high_risk": False},

    # --- CRM / marketing / sales / product analytics ---
    {"name": "Salesforce", "patterns": _p("Salesforce", "Salesforce.com"), "high_risk": False},
    {"name": "Salesforce CRM Analytics", "patterns": _p("CRM Analytics", "CRMA", "Tableau CRM", "Einstein Analytics"), "high_risk": False},
    {"name": "Salesforce Data Cloud", "patterns": _p("Data Cloud", "Data 360"), "high_risk": True},  # generic phrase
    {"name": "HubSpot", "patterns": _p("HubSpot"), "high_risk": False},
    {"name": "CRMs", "patterns": _p("CRM", "CRMs"), "high_risk": True},
    {"name": "Query Tools", "patterns": _p("query tool", "query tools"), "high_risk": True},
    {"name": "Adobe Analytics", "patterns": _p("Adobe Analytics"), "high_risk": False},
    {"name": "Adobe CJA", "patterns": _p("Adobe CJA", "Customer Journey Analytics"), "high_risk": False},
    {"name": "Adobe Target", "patterns": _p("Adobe Target"), "high_risk": False},
    {"name": "Google Analytics", "patterns": _p("Google Analytics"), "high_risk": False},
    {"name": "Google Sheets", "patterns": _p("Google Sheets"), "high_risk": False},
    {"name": "Google Slides", "patterns": _p("Google Slides"), "high_risk": False},
    {"name": "Google Workspace", "patterns": _p("Google Workspace"), "high_risk": False},
    {"name": "Amplitude", "patterns": _p("Amplitude"), "high_risk": False},
    {"name": "Mixpanel", "patterns": _p("Mixpanel"), "high_risk": False},
    {"name": "ZoomInfo", "patterns": _p("ZoomInfo"), "high_risk": False},
    {"name": "Clearbit", "patterns": _p("Clearbit"), "high_risk": False},
    {"name": "6sense", "patterns": _p("6sense"), "high_risk": False},
    {"name": "Datorama", "patterns": _p("Datorama"), "high_risk": False},
    {"name": "Optimizely", "patterns": _p("Optimizely"), "high_risk": False},
    {"name": "VWO", "patterns": _p("VWO"), "high_risk": True},
    {"name": "CAPI", "patterns": _p("CAPI"), "high_risk": True},  # ambiguous short acronym
    {"name": "Canva", "patterns": _p("Canva"), "high_risk": False},
    {"name": "Twilio", "patterns": _p("Twilio"), "high_risk": False},
    {"name": "ConnectWise", "patterns": _p("ConnectWise"), "high_risk": False},
    {"name": "D&B", "patterns": _p("D&B", "Dun & Bradstreet"), "high_risk": True},
    {"name": "A/B testing", "patterns": _p("A/B testing", "A/B test", "AB testing"), "high_risk": False},
    {"name": "Zoho", "patterns": _p("Zoho"), "high_risk": False},

    # --- ERP / finance / specialized business systems ---
    {"name": "SAP", "patterns": _p("SAP"), "high_risk": True},
    {"name": "ERP", "patterns": _p("ERP"), "high_risk": False},
    {"name": "GFEBS", "patterns": _p("GFEBS"), "high_risk": False},
    {"name": "Epicor", "patterns": _p("Epicor"), "high_risk": False},
    {"name": "Infor LN", "patterns": _p("Infor LN"), "high_risk": False},
    {"name": "Infor Visual", "patterns": _p("Infor Visual"), "high_risk": False},
    {"name": "IFS", "patterns": _p("IFS"), "high_risk": True},  # literally just the word "ifs" will hit
    {"name": "Workday", "patterns": _p("Workday"), "high_risk": True},  # "a typical workday" is common phrasing in postings
    {"name": "QuickBooks", "patterns": _p("QuickBooks"), "high_risk": False},
    {"name": "Tagetik", "patterns": _p("Tagetik"), "high_risk": False},
    {"name": "Winshuttle", "patterns": _p("Winshuttle"), "high_risk": False},
    {"name": "Netezza", "patterns": _p("Netezza"), "high_risk": False},
    {"name": "Addepar", "patterns": _p("Addepar"), "high_risk": False},

    # --- Stats / misc software ---
    {"name": "SAS", "patterns": _p("SAS"), "high_risk": False},
    {"name": "SPSS", "patterns": _p("SPSS"), "high_risk": False},
    {"name": "TOAD for Oracle", "patterns": _p("TOAD", "Toad for Oracle"), "high_risk": False},
    {"name": "SQL editor", "patterns": _p("SQL editor", "SQL editors"), "high_risk": True},  # vague generic phrase
    {"name": "Slack", "patterns": _p("Slack"), "high_risk": False},
    {"name": "Cognos", "patterns": _p("Cognos"), "high_risk": False},
    {"name": "Slate", "patterns": _p("Slate"), "high_risk": True},  # common word

    # --- Classification / taxonomy systems (job/labor market coding) ---
    {"name": "NAICS", "patterns": _p("NAICS"), "high_risk": True},
    {"name": "CIP", "patterns": _p("CIP"), "high_risk": True},
    {"name": "ESCO", "patterns": _p("ESCO"), "high_risk": True},
    {"name": "O*NET-SOC", "patterns": _p("O*NET-SOC", "O-NET-SOC", "ONET-SOC"), "high_risk": True},

    # --- Healthcare-specific quality metrics ---
    {"name": "HEDIS", "patterns": _p("HEDIS"), "high_risk": True},
    {
        "name": "STARS (Medicare)",
        "patterns": _p("Medicare Stars", "Medicare STAR rating", "STARS rating", "STARS program"),
        "high_risk": True,  # narrowed on purpose
    },
]
# Compile every pattern once, up front, rather than re-compiling per posting.
for _skill in SKILLS:
    _skill["compiled"] = [re.compile(pattern, re.IGNORECASE) for pattern in _skill["patterns"]]


def find_skills_in_text(text: str) -> set[str]:
    """Return the set of canonical skill names mentioned anywhere in text."""
    found = set()
    for skill in SKILLS:
        for pattern in skill["compiled"]:
            if pattern.search(text):
                found.add(skill["name"])
                break  # one pattern hit is enough, move to the next skill
    return found


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

ROLES_IN_ORDER = [
    "Data Analyst",
    "Data Scientist",
    "Data Engineer",
    "Data Architect",
    "Analytics Engineer",
    "ML Engineer",
    "Unclassified",
]


def main() -> None:
    with open(INPUT_PATH, "r", encoding="utf-8") as f:
        postings = json.load(f)

    print(f"Loaded {len(postings)} postings from {INPUT_PATH}")

    # counts[skill_name][role] = number of postings in that role mentioning the skill
    counts: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    role_totals: dict[str, int] = defaultdict(int)
    per_posting_results = []

    working_on = 0

    for posting in postings:
        working_on += 1
        if working_on % 50 == 0:
            print(f"Working on posting {working_on}/{len(postings)}")
        role = classify_role(posting.get("title", ""))
        role_totals[role] += 1

        plain_text = strip_html(posting.get("description_html", ""))
        matched_skills = find_skills_in_text(plain_text)

        for skill_name in matched_skills:
            counts[skill_name][role] += 1

        per_posting_results.append({
            "company": posting.get("company", ""),
            "title": posting.get("title", ""),
            "role_category": role,
            "url": posting.get("url", ""),
            "skills_found": sorted(matched_skills),
        })

    roles_present = [r for r in ROLES_IN_ORDER if role_totals.get(r, 0) > 0]

    print("\nPostings by role:")
    for role in roles_present:
        print(f"  {role}: {role_totals[role]}")

    # Counting a skill by *fraction of postings that mention it* (not raw
    # mention count) matters here because role categories will have very
    # different total posting counts; a skill in 8 of 10 Data Engineer
    # postings is a much stronger signal than 8 of 200 Data Analyst ones,
    # and the _pct columns are what make that comparable across roles.
    summary_rows = []
    for skill in SKILLS:
        skill_name = skill["name"]
        row = {"skill": skill_name, "high_risk": skill["high_risk"]}
        total = 0
        for role in roles_present:
            role_count = counts[skill_name].get(role, 0)
            role_total = role_totals[role]
            pct = round(100 * role_count / role_total, 1) if role_total else 0.0
            row[f"{role}_count"] = role_count
            row[f"{role}_pct"] = pct
            total += role_count
        row["total_count"] = total
        summary_rows.append(row)

    summary_rows.sort(key=lambda r: r["total_count"], reverse=True)

    # --- CSV output ---
    fieldnames = ["skill", "total_count"]
    for role in roles_present:
        fieldnames += [f"{role}_count", f"{role}_pct"]
    fieldnames.append("high_risk")

    with open(CSV_OUTPUT_PATH, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in summary_rows:
            writer.writerow(row)

    # --- JSON output: summary + per-posting detail, for anything you want
    # to drill into later (e.g. "show me every posting that mentioned RAG") ---
    with open(JSON_OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump({
            "role_totals": role_totals,
            "skill_summary": summary_rows,
            "postings": per_posting_results,
        }, f, indent=2, ensure_ascii=False)

    print(f"\nSaved summary to {CSV_OUTPUT_PATH} and {JSON_OUTPUT_PATH}")

    high_risk_skills = [s["name"] for s in SKILLS if s["high_risk"]]
    print(
        f"\n{len(high_risk_skills)} skills are flagged high_risk (common words, short "
        f"acronyms, or generic phrases) — spot-check a sample of their matched "
        f"postings before trusting the counts:"
    )
    print(", ".join(high_risk_skills))


if __name__ == "__main__":
    main()