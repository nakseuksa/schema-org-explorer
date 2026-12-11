#!/usr/bin/env python3
"""
Build the complete Schema.org dataset for the Schema.org Explorer SPA.
Reads official schemaorg-current-https.jsonld and full.html to guarantee 100% coverage
of all 1,485 types, datatypes, and enumeration members, enriched with Chinese titles,
explanations, SEO tips, property tables, and incoming-reference mappings.
"""

import json
import os
import re
from collections import defaultdict

SCRATCH_DIR = "/home/wanghaichen/.gemini/antigravity-cli/brain/a1e0a5e3-8efd-4fae-8248-69cb389eda24/scratch"
JSONLD_PATH = os.path.join(SCRATCH_DIR, "schemaorg-current-https.jsonld")
FULL_HTML_PATH = os.path.join(SCRATCH_DIR, "full.html")
OUT_DIR = "/home/wanghaichen/schema-org-explorer/data"
OUT_JS_PATH = os.path.join(OUT_DIR, "schema-data.js")
ZH_TRANS_PATH = os.path.join(OUT_DIR, "zh-translations.json")

# High-value curated Chinese entries for core, popular, and SEO-critical Schema.org types
CURATED_ZH = {
    "Thing": {
        "zh": "事物（根类型）",
        "zhDesc": "Schema.org 中最通用、最顶层的实体根类型。所有实体类型均直接或间接继承自 Thing，因此都共享 name（名称）、description（描述）、url（链接）、image（图片）、sameAs（权威同义链接）等核心基础属性。",
        "seo": "实际标注网页时，请尽量选择 Thing 下更具体的子类（如 Article、Product、LocalBusiness），不要直接用泛化的 Thing。",
        "rec": ["name", "description", "url", "image", "sameAs", "identifier"],
    },
    "DataType": {
        "zh": "基础数据类型",
        "zhDesc": "定义 Schema.org 属性取值的基础数据类型根节点，包括布尔值（Boolean）、日期时间（Date / DateTime / Time）、数值（Number / Integer / Float）、文本（Text / URL）及物理量（Quantity）。",
    },
    "Boolean": {
        "zh": "布尔值",
        "zhDesc": "表示真（true）或假（false）的逻辑数据类型。在 JSON-LD 中直接使用 JSON 原生布尔字面量 true 或 false。",
    },
    "True": {
        "zh": "真（布尔枚举值）",
        "zhDesc": "表示布尔值“真”。在 JSON-LD 中通常直接写原生 true，或在 Microdata/RDFa 中使用 https://schema.org/True。",
    },
    "False": {
        "zh": "假（布尔枚举值）",
        "zhDesc": "表示布尔值“假”。在 JSON-LD 中通常直接写原生 false，或在 Microdata/RDFa 中使用 https://schema.org/False。",
    },
    "Date": {
        "zh": "日期",
        "zhDesc": "遵循 ISO 8601 标准的日期字符串，常见格式为 YYYY-MM-DD（例如 \"2026-12-11\"），广泛用于发布日期、出生日期、活动日期等属性。",
    },
    "DateTime": {
        "zh": "日期时间",
        "zhDesc": "遵循 ISO 8601 标准的完整日期与时间字符串，推荐带时区偏移量（例如 \"2026-12-11T20:00:00+08:00\"），常用于文章发布/更新时间、活动开始时间等。",
    },
    "Time": {
        "zh": "时间",
        "zhDesc": "遵循 ISO 8601 标准的时刻字符串，格式为 hh:mm:ss 或 hh:mm（例如 \"09:00:00\"），常用于营业时间（opens / closes）。",
    },
    "Number": {
        "zh": "数值",
        "zhDesc": "通用数字类型（整数或浮点数）。在 JSON-LD 中直接写数字字面量（如 99.5）或使用英文句点作为小数点的数字字符串，不要混入货币符号。",
    },
    "Integer": {
        "zh": "整数",
        "zhDesc": "整数数值类型（如评分总数、评论数、页数、库存数量等），在 JSON-LD 中直接写整数，如 42。",
    },
    "Float": {
        "zh": "浮点数",
        "zhDesc": "带小数的浮点数值类型（如经纬度坐标、平均评分 4.8 等）。",
    },
    "Text": {
        "zh": "文本字符串",
        "zhDesc": "通用纯文本字符串类型，是 Schema.org 中最常见的基础值类型，如名称、简介、地址文本等。",
    },
    "URL": {
        "zh": "网址链接",
        "zhDesc": "合法的完整网址（推荐以 https:// 开头），用于指向网页、图片、Logo、权威百科主页等资源。",
    },
    "CssSelectorType": {
        "zh": "CSS 选择器文本",
        "zhDesc": "表示一个合法 CSS 选择器的字符串（例如 \".article-body\"），常用于 SpeakableSpecification 指定适合语音朗读的页面区域。",
    },
    "XPathType": {
        "zh": "XPath 表达式文本",
        "zhDesc": "表示一个合法 XPath 路径表达式的字符串，用于精确定位网页 DOM 节点（常用于 SpeakableSpecification）。",
    },
    "PronounceableText": {
        "zh": "可发音文本",
        "zhDesc": "带有语音标注（如音标、语言代码）的文本数据类型，用于辅助语音助手准确朗读专有名词。",
    },
    "Quantity": {
        "zh": "物理量 / 度量",
        "zhDesc": "表示距离、时长、能量、质量等可度量数值的数据类型，具体子类包含 Distance、Duration、Energy、Mass。",
    },
    "Duration": {
        "zh": "持续时长",
        "zhDesc": "遵循 ISO 8601 时长格式的字符串，例如 \"PT30M\"（30 分钟）、\"PT1H15M\"（1 小时 15 分钟），广泛用于视频时长、菜谱烹饪时间、课程时长。",
    },
    "Distance": {
        "zh": "距离",
        "zhDesc": "表示长度或空间距离的物理量（例如 \"12 km\" 或配合 QuantitativeValue 结构化表示）。",
    },
    "Mass": {
        "zh": "质量 / 重量",
        "zhDesc": "表示物体质量或重量的物理量（例如 \"500 g\"、\"1.2 kg\"）。",
    },
    "Energy": {
        "zh": "能量 / 热量",
        "zhDesc": "表示能量或食物热量（例如 \"240 calories\"），常用于营养成分信息（NutritionInformation）。",
    },
    # Top-level Thing branches
    "CreativeWork": {
        "zh": "创作作品",
        "zhDesc": "涵盖所有人类或 AI 创作的内容形态，是文章、网页、书籍、电影、音乐、菜谱、软件应用、课程、视频、数据集等类型的共同父类。",
        "rec": ["name", "author", "datePublished", "description", "url", "inLanguage"],
    },
    "Organization": {
        "zh": "组织机构",
        "zhDesc": "表示公司、学校、非营利组织、政府部门、俱乐部、运动队等组织实体。常用于网站首页声明品牌主体、Logo、官方社交媒体链接及客服联系方式。",
        "seo": "Google 推荐在官网首页标注 Organization，配合 logo、sameAs、contactPoint 增强知识图谱与品牌展示。",
        "rec": ["name", "url", "logo", "description", "sameAs", "contactPoint"],
    },
    "Person": {
        "zh": "人物",
        "zhDesc": "表示自然人（在世、已故或虚构人物），广泛用于标注文章作者（author）、企业创始人（founder）、演员、讲师、个人主页及简历。",
        "seo": "作为 Article.author 时，建议补充 url 和 sameAs 属性，有助于提升作者权威度（E-E-A-T）识别。",
        "rec": ["name", "url", "jobTitle", "worksFor", "image", "sameAs"],
    },
    "Place": {
        "zh": "地点 / 场所",
        "zhDesc": "表示具有物理地理位置的事物，如城市、地标、建筑、公园、门店、酒店或活动场地，核心属性包含 address（地址）与 geo（经纬度坐标）。",
        "rec": ["name", "address", "geo", "telephone", "url"],
    },
    "Product": {
        "zh": "商品 / 产品",
        "zhDesc": "表示任何可供出售或提供的实体商品、虚拟产品或服务（如鞋服、电子设备、SaaS 订阅、门票等）。核心搭配 offers（价格与库存）、brand（品牌）、aggregateRating（综合评分）与 review（评价）。",
        "seo": "电商核心 SEO 类型！配置 offers（含 price、priceCurrency、availability）和评分后，可在 Google 搜索展示价格、库存状态和星级评分富媒体摘要。",
        "rec": ["name", "image", "description", "sku", "brand", "offers", "aggregateRating"],
    },
    "Event": {
        "zh": "活动 / 事件",
        "zhDesc": "表示在特定时间与地点（或线上）发生的活动，如演唱会、技术大会、展览、促销活动、课程场次等。必填核心属性通常是 name、startDate、location。",
        "seo": "Google 搜索支持 Event 富媒体卡片，可展示活动时间、场馆、票价与售票状态（eventStatus / eventAttendanceMode）。",
        "rec": ["name", "startDate", "endDate", "eventStatus", "location", "organizer", "offers"],
    },
    "Action": {
        "zh": "动作 / 交互行为",
        "zhDesc": "表示由执行者（agent）对目标对象（object）发起的具体行为（如搜索、购买、预订、阅读、观看）。常配合 EntryPoint 声明网站搜索框（SearchAction）或应用内可执行操作。",
        "rec": ["name", "target", "object", "actionStatus"],
    },
    "Intangible": {
        "zh": "无形实体 / 抽象概念",
        "zhDesc": "用于归纳非物理实体的辅助大类，旗下包含 Offer（报价）、Rating（评分）、JobPosting（招聘）、Service（服务）、BreadcrumbList（面包屑）、StructuredValue（结构化值，如地址/营业时间）以及所有 Enumeration（枚举类）。",
    },
    "MedicalEntity": {
        "zh": "医疗健康实体",
        "zhDesc": "医疗与健康领域词汇的根类，涵盖疾病症状（MedicalCondition）、药物（Drug）、诊疗手术（MedicalProcedure）、解剖结构（AnatomicalStructure）及医学指南等。",
    },
    "BioChemEntity": {
        "zh": "生物化学实体",
        "zhDesc": "面向生命科学和生物信息学的顶层实体类型，涵盖基因（Gene）、蛋白质（Protein）、分子实体（MolecularEntity）及化学物质（ChemicalSubstance）等。",
    },
    "Taxon": {
        "zh": "生物分类单元",
        "zhDesc": "表示生物学分类体系中的一个分类单元（如界、门、纲、目、科、属、种），用于描述动植物或微生物物种及其学名、上级分类关系。",
        "rec": ["name", "taxonRank", "parentTaxon", "alternateName"],
    },
    # CreativeWork key subtypes
    "Article": {
        "zh": "文章",
        "zhDesc": "通用文章类型，涵盖新闻报道、深度分析、技术专栏、博客帖子等。若内容明确属于新闻或博客，推荐优先使用子类 NewsArticle 或 BlogPosting。",
        "seo": "Google 富媒体支持类型：建议完整填写 headline、image、datePublished、dateModified、author 与 publisher。",
        "rec": ["headline", "description", "image", "author", "publisher", "datePublished", "dateModified"],
    },
    "BlogPosting": {
        "zh": "博客文章",
        "zhDesc": "Article 的具体子类，专门用于个人博客、企业官方博客或技术专栏的单篇文章页面。",
        "seo": "博客文章最推荐使用的类型，配合 headline、author（含 url）、datePublished、dateModified、image 可优化搜索结果标题与日期展示。",
        "rec": ["headline", "description", "image", "author", "publisher", "datePublished", "dateModified", "mainEntityOfPage"],
    },
    "NewsArticle": {
        "zh": "新闻文章",
        "zhDesc": "用于新闻媒体、资讯网站发布的时事报道与新闻稿件，有助于在 Google 新闻和热门资讯卡片中获得更准确的展示。",
        "seo": "新闻站点核心类型，务必保证 datePublished 与 dateModified 包含准确时区（ISO 8601）。",
        "rec": ["headline", "image", "datePublished", "dateModified", "author", "publisher", "description"],
    },
    "TechArticle": {
        "zh": "技术文档 / 技术文章",
        "zhDesc": "面向开发者或专业人士的技术指南、API 教程、架构说明与故障排查文章，支持 proficiencyLevel（难度级别）与 dependencies（前置依赖）等专属属性。",
        "rec": ["headline", "description", "proficiencyLevel", "dependencies", "author", "datePublished"],
    },
    "ScholarlyArticle": {
        "zh": "学术论文",
        "zhDesc": "用于科研论文、期刊文章、会议论文或预印本页面，常与 author、isPartOf（期刊/文集）、citation 等属性搭配使用。",
        "rec": ["headline", "author", "datePublished", "isPartOf", "abstract", "sameAs"],
    },
    "WebSite": {
        "zh": "网站",
        "zhDesc": "描述整个网站（而非单个网页），通常放在网站首页，用于向搜索引擎声明站点名称（name）、官方域名（url）以及站内搜索入口（potentialAction -> SearchAction）。",
        "seo": "Google 站点名称（Site Name）展示的关键依据，推荐在首页配置 WebSite。",
        "rec": ["name", "alternateName", "url", "potentialAction"],
    },
    "WebPage": {
        "zh": "网页",
        "zhDesc": "描述单个网页本身，可包含页面面包屑（breadcrumb）、主要实体（mainEntity）、所属网站（isPartOf）和最近审核时间等元信息。",
        "rec": ["name", "url", "description", "isPartOf", "breadcrumb", "dateModified"],
    },
    "FAQPage": {
        "zh": "常见问题页面（FAQ）",
        "zhDesc": "专门用于包含多个“官方问答对”的常见问题帮助页。通过 mainEntity 数组嵌套多个 Question，每个 Question 下通过 acceptedAnswer 嵌套一个 Answer。",
        "seo": "注意：页面上的问答必须真实可见，且由网站官方提供（若允许用户自由提交多个回答，应使用 QAPage）。",
        "rec": ["mainEntity"],
    },
    "QAPage": {
        "zh": "社区问答页面",
        "zhDesc": "适用于论坛、问答社区（如 Stack Overflow、知乎问题页）等单个问题对应多个用户回答的场景，支持 acceptedAnswer（最佳答案）和 suggestedAnswer（其他回答）。",
        "seo": "Google 支持 Q&A 富媒体展示，可呈现点赞数（upvoteCount）和采纳答案。",
        "rec": ["mainEntity"],
    },
    "Question": {
        "zh": "问题",
        "zhDesc": "表示 FAQPage 或 QAPage 中的具体提问，包含问题文本（name / text）、回答数（answerCount）、采纳答案（acceptedAnswer）及点赞数（upvoteCount）。",
        "rec": ["name", "text", "answerCount", "acceptedAnswer"],
    },
    "Answer": {
        "zh": "回答",
        "zhDesc": "表示针对某个 Question 的具体答复，通常作为 acceptedAnswer 或 suggestedAnswer 的值嵌套使用。",
        "rec": ["text", "author", "dateCreated", "upvoteCount"],
    },
    "HowTo": {
        "zh": "操作指南 / 步骤教程",
        "zhDesc": "描述分步骤完成某项任务的指导教程（例如如何配置环境、如何组装家具），支持 step（步骤列表）、tool（工具）、supply（材料）与 totalTime（总耗时）。",
        "rec": ["name", "description", "totalTime", "step"],
    },
    "HowToStep": {
        "zh": "教程步骤",
        "zhDesc": "HowTo 或 Recipe 中的单个操作步骤，可包含步骤标题（name）、详细说明（text）、示意图（image）与锚点链接（url）。",
        "rec": ["name", "text", "image", "url"],
    },
    "Recipe": {
        "zh": "菜谱 / 食谱",
        "zhDesc": "专门用于美食食谱页面，支持食材列表（recipeIngredient）、制作步骤（recipeInstructions）、准备/烹饪时长（prepTime / cookTime）、营养信息与评分。",
        "seo": "Google 高转化率富媒体类型，可在搜索结果中直接展示成品图、耗时、热量与星级评分。",
        "rec": ["name", "image", "author", "prepTime", "cookTime", "recipeYield", "recipeIngredient", "recipeInstructions"],
    },
    "Book": {
        "zh": "图书 / 书籍",
        "zhDesc": "表示出版书籍或电子书，支持作者（author）、ISBN 书号（isbn）、版本信息（workExample）、出版社（publisher）与评分。",
        "rec": ["name", "author", "isbn", "datePublished", "publisher", "inLanguage"],
    },
    "Movie": {
        "zh": "电影",
        "zhDesc": "表示影视电影作品，包含导演（director）、主演（actor）、上映日期（dateCreated）、片长（duration）与影评评分（aggregateRating）。",
        "rec": ["name", "image", "director", "actor", "dateCreated", "duration", "aggregateRating"],
    },
    "TVSeries": {
        "zh": "电视剧 / 剧集",
        "zhDesc": "表示连续剧、动漫番剧或综艺节目系列，可嵌套多个季（containsSeason）和分集（episode）。",
        "rec": ["name", "description", "numberOfSeasons", "actor", "director"],
    },
    "MusicRecording": {
        "zh": "音乐单曲 / 录音作品",
        "zhDesc": "表示一首具体的音乐曲目，包含演唱者（byArtist）、所属专辑（inAlbum）、时长（duration）与流派。",
        "rec": ["name", "byArtist", "inAlbum", "duration", "url"],
    },
    "MusicAlbum": {
        "zh": "音乐专辑",
        "zhDesc": "表示一张音乐专辑，包含歌手（byArtist）、曲目数量（numTracks）、发行日期与曲目列表（track）。",
        "rec": ["name", "byArtist", "numTracks", "datePublished"],
    },
    "PodcastSeries": {
        "zh": "播客节目系列",
        "zhDesc": "表示一档播客节目（RSS Feed 级别），包含主播（author）、订阅地址（webFeed）和简介。",
        "rec": ["name", "description", "author", "webFeed", "url"],
    },
    "PodcastEpisode": {
        "zh": "播客单集",
        "zhDesc": "表示播客系列中的某一期节目，包含所属节目（partOfSeries）、音频文件（associatedMedia）与时长（timeRequired）。",
        "rec": ["name", "description", "datePublished", "timeRequired", "partOfSeries"],
    },
    "VideoObject": {
        "zh": "视频对象",
        "zhDesc": "描述嵌入或发布在网页上的视频内容，包含缩略图（thumbnailUrl）、上传时间（uploadDate）、时长（duration）、播放页（embedUrl）及关键片段（hasPart -> Clip）。",
        "seo": "Google 视频富媒体搜索结果的核心类型，配合 Clip 可在搜索结果展示时间轴章节跳转。",
        "rec": ["name", "description", "thumbnailUrl", "uploadDate", "duration", "contentUrl", "embedUrl"],
    },
    "ImageObject": {
        "zh": "图片对象",
        "zhDesc": "以结构化方式描述一张图片，包含图片 URL（contentUrl）、宽高（width / height）、版权许可（license）与摄影者/作者信息。",
        "rec": ["contentUrl", "url", "width", "height", "caption", "license"],
    },
    "AudioObject": {
        "zh": "音频对象",
        "zhDesc": "描述音频文件资源（如播客音频、音效、朗读文件），包含音频地址（contentUrl）、编码格式（encodingFormat）与时长（duration）。",
        "rec": ["name", "contentUrl", "encodingFormat", "duration"],
    },
    "SoftwareApplication": {
        "zh": "软件应用",
        "zhDesc": "描述桌面软件、Web 应用或移动 App（更具体的子类包括 MobileApplication、WebApplication、VideoGame），支持运行平台、应用分类、价格和评分。",
        "seo": "Google 支持 SoftwareApplication 富媒体摘要，可展示星级评分、免费/价格及适用系统。",
        "rec": ["name", "operatingSystem", "applicationCategory", "offers", "aggregateRating", "url"],
    },
    "MobileApplication": {
        "zh": "移动应用（App）",
        "zhDesc": "专门用于 iOS / Android 手机应用的描述，继承 SoftwareApplication，可补充系统版本要求与安装包信息。",
        "rec": ["name", "operatingSystem", "applicationCategory", "offers", "aggregateRating"],
    },
    "WebApplication": {
        "zh": "Web 应用 / 在线工具",
        "zhDesc": "专门用于浏览器中运行的 SaaS 产品或在线工具，可声明 browserRequirements（浏览器要求）与价格方案。",
        "rec": ["name", "url", "applicationCategory", "browserRequirements", "offers"],
    },
    "Course": {
        "zh": "课程",
        "zhDesc": "描述在线或线下教育课程，包含课程名称、简介、提供机构（provider）以及开课班次（hasCourseInstance）。",
        "seo": "Google 支持 Course 列表和详情富媒体卡片，便于用户在搜索中直接查看课程机构、评分与学费。",
        "rec": ["name", "description", "provider", "offers", "hasCourseInstance"],
    },
    "Dataset": {
        "zh": "数据集",
        "zhDesc": "描述可供下载或检索的科研数据集、开放政府数据或机器学习数据集，支持数据下载分发（distribution -> DataDownload）、许可证（license）和创建者。",
        "seo": "Google Dataset Search（数据集搜索引擎）直接依赖此 Schema 索引全球公开数据集。",
        "rec": ["name", "description", "url", "creator", "license", "distribution", "keywords"],
    },
    "Review": {
        "zh": "单条评论 / 评测",
        "zhDesc": "表示某位作者对商品、电影、餐厅、书籍或软件的单篇评价或打分，核心字段为 itemReviewed（被评对象）、reviewRating（评分）与 author（评价者）。",
        "seo": "作为 Product、Recipe、LocalBusiness 等类型的 review 属性嵌入时可增强搜索信任度。",
        "rec": ["itemReviewed", "reviewRating", "author", "reviewBody", "datePublished"],
    },
    "Comment": {
        "zh": "用户评论 / 留言",
        "zhDesc": "表示文章下方、帖子或社交动态中的一条讨论评论（不含专业打分评测），常用于 DiscussionForumPosting。",
        "rec": ["text", "author", "datePublished", "upvoteCount"],
    },
    "DiscussionForumPosting": {
        "zh": "论坛帖子 / 社区讨论帖",
        "zhDesc": "描述论坛、BBS、Reddit 或社区讨论主题帖，支持发帖人（author）、正文（text）、互动统计与回复列表（comment）。",
        "seo": "Google 专门支持论坛与社区内容的富媒体呈现。",
        "rec": ["headline", "text", "author", "datePublished", "url", "comment"],
    },
    "SocialMediaPosting": {
        "zh": "社交媒体动态",
        "zhDesc": "描述微博、X/Twitter、LinkedIn 或微信公众号等社交平台上的单条动态帖子。",
        "rec": ["headline", "author", "datePublished", "sharedContent", "url"],
    },
    "CollectionPage": {
        "zh": "聚合列表页",
        "zhDesc": "表示分类目录页、标签归档页或专题合集页，可配合 mainEntity -> ItemList 列出本页收录的条目。",
        "rec": ["name", "description", "url", "mainEntity"],
    },
    "ProfilePage": {
        "zh": "个人/机构资料主页",
        "zhDesc": "表示以展示某个人物或组织资料为核心的页面（如作者主页、社交账号主页），通过 mainEntity 指向对应的 Person 或 Organization。",
        "seo": "Google 推荐社区和创作者平台在用户主页使用 ProfilePage。",
        "rec": ["mainEntity", "dateCreated", "dateModified"],
    },
    "AboutPage": {
        "zh": "关于我们页面",
        "zhDesc": "专门用于网站“关于我们（About Us）”页面的 WebPage 子类，常配合 mainEntity 指向 Organization。",
    },
    "ContactPage": {
        "zh": "联系我们页面",
        "zhDesc": "专门用于网站“联系我们（Contact Us）”页面的 WebPage 子类。",
    },
    "SearchResultsPage": {
        "zh": "搜索结果页",
        "zhDesc": "表示网站站内搜索结果列表页面的 WebPage 子类。",
    },
    "3DModel": {
        "zh": "3D 模型",
        "zhDesc": "描述三维模型资源（如 glTF、USDZ、OBJ 格式），常用于电商 AR 商品预览或 3D 资产库。",
        "rec": ["name", "encoding", "description", "author"],
    },
    # Organization & LocalBusiness subtypes
    "LocalBusiness": {
        "zh": "本地实体商家",
        "zhDesc": "同时继承自 Organization 和 Place，表示拥有实体营业地点的门店或服务机构（如餐厅、诊所、美容院、维修店）。如果存在更细分的子类（如 Restaurant、Dentist、Hotel），应优先使用子类。",
        "seo": "本地 SEO 核心类型！提供 address、geo、telephone、openingHoursSpecification、priceRange 有助于本地搜索与地图展示。",
        "rec": ["name", "image", "address", "geo", "telephone", "openingHoursSpecification", "priceRange", "url"],
    },
    "Corporation": {
        "zh": "企业 / 股份公司",
        "zhDesc": "Organization 的子类，专门用于商业公司与上市企业，可补充股票代码（tickerSymbol）等企业信息。",
        "rec": ["name", "url", "logo", "tickerSymbol", "sameAs"],
    },
    "Restaurant": {
        "zh": "餐厅",
        "zhDesc": "FoodEstablishment / LocalBusiness 的子类，用于实体餐馆。支持菜系（servesCuisine）、菜单链接（hasMenu）、是否接受预订（acceptsReservations）与营业时间。",
        "seo": "餐饮门店本地 SEO 必备类型。",
        "rec": ["name", "image", "address", "telephone", "servesCuisine", "priceRange", "openingHoursSpecification", "hasMenu"],
    },
    "FoodEstablishment": {
        "zh": "餐饮场所",
        "zhDesc": "涵盖餐厅、咖啡馆、面包店、酒吧、快餐店等食品餐饮类商家的父类。",
        "rec": ["name", "address", "servesCuisine", "openingHoursSpecification", "telephone"],
    },
    "CafeOrCoffeeShop": {
        "zh": "咖啡馆",
        "zhDesc": "专门用于咖啡店与茶饮休闲门店的 FoodEstablishment 子类。",
    },
    "Hotel": {
        "zh": "酒店",
        "zhDesc": "LodgingBusiness 的子类，用于描述实体酒店，支持星级评定（starRating）、房型设施、入住退房时间与地址电话。",
        "rec": ["name", "description", "address", "telephone", "starRating", "priceRange", "checkinTime", "checkoutTime"],
    },
    "Store": {
        "zh": "零售商店",
        "zhDesc": "实体零售门店的通用父类，旗下细分了 BookStore、ClothingStore、ElectronicsStore、GroceryStore 等几十种专卖店类型。",
        "rec": ["name", "address", "telephone", "openingHoursSpecification", "priceRange"],
    },
    "OnlineStore": {
        "zh": "在线商城 / 独立站",
        "zhDesc": "专门用于纯线上电子商务网站或品牌独立站（无必须到访的实体门店）的 Organization 子类，支持退货政策（hasMerchantReturnPolicy）。",
        "rec": ["name", "url", "logo", "hasMerchantReturnPolicy", "sameAs"],
    },
    "EducationalOrganization": {
        "zh": "教育机构",
        "zhDesc": "涵盖大学、中小学、培训机构等教育组织的父类，具体子类包括 CollegeOrUniversity、HighSchool、ElementarySchool 等。",
    },
    "CollegeOrUniversity": {
        "zh": "高等院校 / 大学",
        "zhDesc": "表示大学、学院或研究生院等高等教育机构。",
    },
    "GovernmentOrganization": {
        "zh": "政府机构",
        "zhDesc": "表示国家、省市或地方各级政府部门与公共行政机关。",
    },
    "NGO": {
        "zh": "非政府组织（NGO）",
        "zhDesc": "表示公益组织、慈善基金会或非营利性社会团体。",
    },
    "Hospital": {
        "zh": "医院",
        "zhDesc": "医疗机构与公共设施的结合类型，用于标注综合医院、专科医院及其科室（medicalSpecialty）和急诊服务。",
    },
    # Intangible & Helpers
    "Offer": {
        "zh": "商品报价 / 销售方案",
        "zhDesc": "描述某项商品、门票或服务的销售条件，核心属性包含价格（price）、币种（priceCurrency）、库存状态（availability）、购买链接（url）与卖家（seller）。通常嵌套在 Product.offers 或 Event.offers 中。",
        "seo": "Product 和 Event 富媒体展示价格与库存的必备嵌套对象！",
        "rec": ["price", "priceCurrency", "availability", "url", "priceValidUntil", "itemCondition", "seller"],
    },
    "AggregateOffer": {
        "zh": "聚合报价区间",
        "zhDesc": "当同一商品存在多个卖家或多种规格价格区间时使用，提供最低价（lowPrice）、最高价（highPrice）、报价数量（offerCount）与币种（priceCurrency）。",
        "rec": ["lowPrice", "highPrice", "priceCurrency", "offerCount"],
    },
    "Brand": {
        "zh": "品牌",
        "zhDesc": "描述商品或组织旗下的商业品牌名称与 Logo，常嵌套在 Product.brand 中。",
        "rec": ["name", "logo", "url"],
    },
    "Rating": {
        "zh": "单次评分",
        "zhDesc": "表示一条具体的数值打分（例如 5 分制打 4.5 分），包含 ratingValue、bestRating（默认 5）、worstRating（默认 1）。常用于 Review.reviewRating。",
        "rec": ["ratingValue", "bestRating", "worstRating"],
    },
    "AggregateRating": {
        "zh": "综合平均评分",
        "zhDesc": "汇总多条用户打分后的平均分对象，核心字段为 ratingValue（平均分）、reviewCount 或 ratingCount（评价/评分人数）。",
        "seo": "在搜索引擎结果页展示“星级评分（Review Snippet）”的关键结构，评分数据必须真实来源于页面可见用户评价。",
        "rec": ["ratingValue", "reviewCount", "ratingCount", "bestRating", "worstRating"],
    },
    "BreadcrumbList": {
        "zh": "面包屑导航列表",
        "zhDesc": "表示当前网页在网站层级结构中的路径（如 首页 > 科技 > 手机），通过 itemListElement 包含一组有序的 ListItem。",
        "seo": "Google 会直接采用 BreadcrumbList 替代搜索结果中的原始 URL 路径，大幅提升可读性与点击率。",
        "rec": ["itemListElement"],
    },
    "ItemList": {
        "zh": "条目列表",
        "zhDesc": "表示一组有序或无序的条目集合（如排行榜、轮播列表、分类商品列表），通过 itemListElement 列出每个 ListItem。",
        "rec": ["name", "numberOfItems", "itemListElement"],
    },
    "ListItem": {
        "zh": "列表项",
        "zhDesc": "ItemList 或 BreadcrumbList 中的单个元素，包含序号（position，从 1 开始）、名称（name）与链接（item / url）。",
        "rec": ["position", "name", "item"],
    },
    "JobPosting": {
        "zh": "职位招聘信息",
        "zhDesc": "描述企业发布的招聘岗位，包含职位名称（title）、岗位描述（description）、招聘公司（hiringOrganization）、工作地点（jobLocation）、薪资范围（baseSalary）与发布/截止日期。",
        "seo": "Google Jobs 招聘搜索卡片的唯一接入标准！支持标注远程办公（jobLocationType: TELECOMMUTE）。",
        "rec": ["title", "description", "datePosted", "validThrough", "employmentType", "hiringOrganization", "jobLocation", "baseSalary"],
    },
    "Service": {
        "zh": "服务项目",
        "zhDesc": "描述组织或个人提供的专业服务（如法律咨询、云主机托管、家政清洁、设计外包），支持服务提供方（provider）、覆盖区域（areaServed）与报价（offers）。",
        "rec": ["name", "serviceType", "provider", "areaServed", "description", "offers"],
    },
    "StructuredValue": {
        "zh": "结构化值",
        "zhDesc": "用于封装具有多字段复合结构的属性值的父类，旗下包含 PostalAddress（地址）、GeoCoordinates（坐标）、MonetaryAmount（金额）、OpeningHoursSpecification（营业时间）与 QuantitativeValue（量化数值）。",
    },
    "PostalAddress": {
        "zh": "邮寄/物理地址",
        "zhDesc": "结构化描述街道地址、城市、省/州、邮编和国家代码，常嵌套在 Place.address、LocalBusiness.address 或 Organization.address 中。",
        "rec": ["streetAddress", "addressLocality", "addressRegion", "postalCode", "addressCountry"],
    },
    "GeoCoordinates": {
        "zh": "地理经纬度坐标",
        "zhDesc": "以精确纬度（latitude）和经度（longitude）标识物理位置，常嵌套在 Place.geo 或 LocalBusiness.geo 中。",
        "rec": ["latitude", "longitude"],
    },
    "OpeningHoursSpecification": {
        "zh": "营业时间规格",
        "zhDesc": "精确描述商家每周营业日（dayOfWeek）、开门时间（opens）和关门时间（closes），常用于 LocalBusiness.openingHoursSpecification。",
        "rec": ["dayOfWeek", "opens", "closes"],
    },
    "ContactPoint": {
        "zh": "联系方式",
        "zhDesc": "描述客服电话、技术支持邮箱、服务语言与覆盖地区，常嵌套在 Organization.contactPoint 中。",
        "rec": ["telephone", "contactType", "email", "areaServed", "availableLanguage"],
    },
    "MonetaryAmount": {
        "zh": "货币金额",
        "zhDesc": "结构化表示带币种的金额或金额区间（currency + value 或 minValue / maxValue），常用于薪资、费用、预算等字段。",
        "rec": ["currency", "value", "minValue", "maxValue"],
    },
    "QuantitativeValue": {
        "zh": "量化数值",
        "zhDesc": "结构化表示带计量单位（unitCode / unitText）的数值或范围（如商品重量、配送天数、年薪数值）。",
        "rec": ["value", "minValue", "maxValue", "unitCode", "unitText"],
    },
    "MerchantReturnPolicy": {
        "zh": "商家退货政策",
        "zhDesc": "描述电商卖家的退换货规则（适用国家、退货期限、退货方式及运费承担），常用于 Product 或 OnlineStore 增强 Google 购物展示。",
        "rec": ["applicableCountry", "returnPolicyCategory", "merchantReturnDays", "returnMethod", "returnFees"],
    },
    "OfferShippingDetails": {
        "zh": "商品配送与运费详情",
        "zhDesc": "描述商品的运费（shippingRate）、配送目的地（shippingDestination）和预计时效（deliveryTime），常嵌套在 Offer.shippingDetails 中。",
        "rec": ["shippingRate", "shippingDestination", "deliveryTime"],
    },
    "EntryPoint": {
        "zh": "交互入口点",
        "zhDesc": "描述某个 Action（如 SearchAction）的请求 URL 模板（urlTemplate）及输入参数规范，是配置网站站内搜索框的必备子对象。",
        "rec": ["urlTemplate", "actionPlatform"],
    },
    "SearchAction": {
        "zh": "搜索动作",
        "zhDesc": "常放在 WebSite.potentialAction 中，向搜索引擎声明网站的站内搜索 URL 格式与查询参数名（query-input）。",
        "rec": ["target", "query-input"],
    },
    "Enumeration": {
        "zh": "枚举基类",
        "zhDesc": "所有预定义标准取值集合的父类（如库存状态 ItemAvailability、商品成色 OfferItemCondition、活动状态 EventStatusType）。其下具体实例作为标准化 URL 取值填入对应属性。",
    },
    "ItemAvailability": {
        "zh": "商品库存状态（枚举）",
        "zhDesc": "定义 Offer.availability 属性的标准库存状态枚举，包括 InStock（有货）、OutOfStock（缺货）、PreOrder（预售）、BackOrder（延期交货）、Discontinued（停产）等。",
    },
    "InStock": {
        "zh": "现货供应（库存枚举值）",
        "zhDesc": "ItemAvailability 的标准枚举值，表示商品当前有现货。在 Offer 中写成 \"availability\": \"https://schema.org/InStock\"。",
    },
    "OutOfStock": {
        "zh": "暂时缺货（库存枚举值）",
        "zhDesc": "ItemAvailability 的标准枚举值，表示商品当前售罄缺货。在 Offer 中写成 \"availability\": \"https://schema.org/OutOfStock\"。",
    },
    "PreOrder": {
        "zh": "预售中（库存枚举值）",
        "zhDesc": "ItemAvailability 的标准枚举值，表示商品支持提前预订/预售。在 Offer 中写成 \"availability\": \"https://schema.org/PreOrder\"。",
    },
    "OfferItemCondition": {
        "zh": "商品成色（枚举）",
        "zhDesc": "定义商品的新旧状态，枚举值包含 NewCondition（全新）、UsedCondition（二手）、RefurbishedCondition（翻新）、DamagedCondition（瑕疵/受损）。",
    },
    "NewCondition": {
        "zh": "全新商品（成色枚举值）",
        "zhDesc": "表示商品为全新未拆封状态，常用于 Offer.itemCondition。",
    },
    "EventStatusType": {
        "zh": "活动状态（枚举）",
        "zhDesc": "定义活动当前是否按期举行、取消、延期或改期（EventScheduled、EventCancelled、EventPostponed、EventRescheduled 等）。",
    },
    "EventScheduled": {
        "zh": "按期举行（活动状态枚举值）",
        "zhDesc": "表示活动将按原定计划正常举办，常用于 Event.eventStatus。",
    },
    "EventAttendanceModeEnumeration": {
        "zh": "活动参与方式（枚举）",
        "zhDesc": "定义活动是线下举行（OfflineEventAttendanceMode）、线上直播（OnlineEventAttendanceMode）还是线上线下混合（MixedEventAttendanceMode）。",
    },
    "DayOfWeek": {
        "zh": "星期几（枚举）",
        "zhDesc": "表示周一至周日及法定节假日的标准枚举（Monday ~ Sunday、PublicHolidays），用于营业时间 OpeningHoursSpecification.dayOfWeek。",
    },
    "SpeakableSpecification": {
        "zh": "可朗读区域规范",
        "zhDesc": "标识网页中适合智能音箱或语音助手朗读的核心摘要区域，通过 cssSelector 或 xpath 指定目标元素。",
        "rec": ["cssSelector", "xpath"],
    },
    "VirtualLocation": {
        "zh": "线上虚拟场地",
        "zhDesc": "用于标注纯线上活动（如网络研讨会、直播）的参会地址，常作为 Event.location 的取值。",
        "rec": ["url", "name"],
    },
    "Drug": {
        "zh": "药品 / 药物",
        "zhDesc": "医疗健康扩展中的核心类型，用于描述处方药或非处方药的活性成分（activeIngredient）、剂型、用法用量、适应症与不良反应。",
        "rec": ["name", "activeIngredient", "dosageForm", "administrationRoute", "description"],
    },
    "MedicalCondition": {
        "zh": "医疗病症 / 疾病",
        "zhDesc": "用于描述疾病、综合征、损伤或健康状况，包含典型症状（signOrSymptom）、可能病因（cause）、治疗方案（possibleTreatment）与风险因素。",
        "rec": ["name", "alternateName", "description", "signOrSymptom", "possibleTreatment"],
    },
    "MedicalProcedure": {
        "zh": "医疗手术 / 诊疗程序",
        "zhDesc": "描述用于诊断、预防或治疗的医学操作、手术或检查流程。",
        "rec": ["name", "procedureType", "howPerformed", "preparation", "followup"],
    },
    "Physician": {
        "zh": "执业医师 / 诊所",
        "zhDesc": "描述个体执业医生或私人诊所，同时继承自医疗组织与本地商家属性。",
    },
    "Vehicle": {
        "zh": "交通工具 / 车辆",
        "zhDesc": "Product 的子类，用于描述汽车、摩托车、自行车等车辆的品牌、型号、排量、燃油类型、里程数（mileageFromOdometer）与车架号（vehicleIdentificationNumber）。",
        "rec": ["name", "brand", "model", "vehicleModelDate", "fuelType", "offers"],
    },
    "Car": {
        "zh": "乘用车 / 汽车",
        "zhDesc": "Vehicle 的子类，专门用于汽车产品页或二手车交易详情页的结构化标注。",
        "rec": ["name", "brand", "model", "vehicleModelDate", "fuelType", "mileageFromOdometer", "offers"],
    },
    "Flight": {
        "zh": "航班",
        "zhDesc": "描述民航航班信息，包含航班号（flightNumber）、航空公司（provider）、出发/到达机场与起降时间，常用于机票行程确认邮件与航旅页面。",
        "rec": ["flightNumber", "provider", "departureAirport", "arrivalAirport", "departureTime", "arrivalTime"],
    },
    "Reservation": {
        "zh": "预订记录",
        "zhDesc": "描述酒店、餐厅、航班、门票或租车等预订订单状态（常用于邮件确认单自动生成日程卡片）。",
        "rec": ["reservationId", "reservationStatus", "underName", "reservationFor"],
    },
    "Order": {
        "zh": "交易订单",
        "zhDesc": "描述用户向商家提交的购买订单，包含订单号（orderNumber）、订单状态（orderStatus）、所购商品（orderedItem）与金额。",
        "rec": ["orderNumber", "orderStatus", "merchant", "orderedItem", "price", "priceCurrency"],
    },
    "ProductGroup": {
        "zh": "多规格商品组",
        "zhDesc": "表示同一款商品的多个变体合集（如同一款 T 恤的不同尺码和颜色），通过 variesBy 声明区分维度，通过 hasVariant 关联各个具体 Product 变体。",
        "seo": "Google 推荐多 SKU 变体商品页使用 ProductGroup + hasVariant，比平铺多个独立 Product 更清晰。",
        "rec": ["name", "productGroupID", "variesBy", "hasVariant", "brand"],
    },
    "Certification": {
        "zh": "资质认证",
        "zhDesc": "描述颁发给产品、组织或人员的正式认证标准（如能效等级认证、ISO 认证、有机认证等）。",
        "rec": ["name", "issuedBy", "certificationIdentification", "certificationStatus"],
    },
}

# Comprehensive token dictionary for generating clean Chinese labels for all 1,485 PascalCase terms
TOKEN_ZH = {
    "3D": "3D", "API": "API", "AMP": "AMP", "ATV": "全地形车", "BBQ": "烧烤",
    "CD": "CD", "CDCPMD": "CDC医疗数据", "CSS": "CSS", "CT": "CT", "DNA": "DNA",
    "DVD": "DVD", "EP": "EP", "EU": "欧盟", "FAQ": "常见问题", "FDA": "FDA",
    "GEO": "地理", "GPS": "GPS", "GTIN": "GTIN", "HTML": "HTML", "HTTP": "HTTP",
    "HVAC": "暖通空调", "ISBN": "ISBN", "ISO": "ISO", "IT": "IT", "MRI": "核磁共振",
    "NGO": "非政府组织", "NFC": "NFC", "OTC": "非处方", "PDF": "PDF", "PET": "PET",
    "QA": "问答", "RNA": "RNA", "RSVP": "回执", "RV": "房车", "RSS": "RSS",
    "SEO": "SEO", "SMS": "短信", "TV": "电视", "UK": "英国", "URL": "网址",
    "US": "美国", "VIN": "车架号", "VIP": "VIP", "VPN": "VPN", "WHO": "世卫组织",
    "XPath": "XPath",
    # Core nouns & modifiers
    "About": "关于", "Accept": "接受", "Access": "访问", "Accommodation": "住宿",
    "Accounting": "会计", "Achieve": "达成", "Action": "动作", "Activate": "激活",
    "Active": "活跃", "Activity": "活动", "Add": "添加", "Address": "地址",
    "Administrative": "行政", "Adult": "成人", "Advertiser": "广告商", "Aerobic": "有氧",
    "Aggregate": "聚合", "Agree": "同意", "Air": "航空", "Airline": "航空公司",
    "Airport": "机场", "Album": "专辑", "Alcohol": "酒精", "Algorithmic": "算法",
    "Algorithmically": "算法增强", "Alignment": "对齐", "All": "全", "Allergies": "过敏",
    "Allocate": "分配", "Anaerobic": "无氧", "Analysis": "分析", "Anatomical": "解剖",
    "Anatomy": "解剖", "Android": "Android", "Anesthesia": "麻醉", "Animal": "动物",
    "Answer": "回答", "Apartment": "公寓", "Append": "追加", "Application": "应用",
    "Apply": "申请", "Aquarium": "水族馆", "Archive": "档案", "Area": "区域",
    "Arm": "臂围", "Arrive": "到达", "Art": "艺术", "Artery": "动脉", "Article": "文章",
    "Ask": "提问", "Aspect": "维度", "Assess": "评估", "Assign": "指派", "Atlas": "地图集",
    "Attendance": "参与", "Attorney": "律师", "Audience": "受众", "Audio": "音频",
    "Audiobook": "有声书", "Audiology": "听力学", "Author": "作者", "Authoritative": "权威",
    "Authorize": "授权", "Auto": "汽车", "Automated": "自动", "Automotive": "汽车",
    "Availability": "可用性", "Award": "奖项", "Ayurvedic": "阿育吠陀",
    "Back": "延期", "Background": "背景", "Bacteria": "细菌", "Bakery": "面包店",
    "Balance": "平衡", "Bank": "银行", "Bar": "酒吧", "Barber": "理发", "Barcode": "条形码",
    "Basic": "基础", "Beach": "海滩", "Beauty": "美容", "Bed": "床位", "Befriend": "加好友",
    "Benefits": "益处", "Bike": "自行车", "Bio": "生物", "Biological": "生物",
    "Blog": "博客", "Blood": "血液", "Boarding": "登机", "Boat": "船只", "Body": "身体",
    "Bone": "骨骼", "Book": "图书", "Bookmark": "书签", "Boolean": "布尔", "Borrow": "借阅",
    "Bowling": "保龄球", "Box": "框", "Brain": "大脑", "Brand": "品牌", "Breadcrumb": "面包屑",
    "Breakfast": "早餐", "Brewery": "酿酒厂", "Bridge": "桥梁", "Broadcast": "广播",
    "Brokerage": "经纪", "Buddhist": "佛教", "Building": "建筑", "Bus": "公交",
    "Business": "商业", "Bust": "胸围", "Buy": "购买",
    "Cable": "有线", "Cafe": "咖啡馆", "Camp": "营地", "Campground": "露营地",
    "Camping": "露营", "Canal": "运河", "Cancel": "取消", "Cancelled": "已取消",
    "Car": "汽车", "Card": "卡片", "Cardiovascular": "心血管", "Care": "护理",
    "Casino": "赌场", "Cassette": "磁带", "Catalog": "目录", "Category": "分类",
    "Catholic": "天主教", "Causes": "病因", "Cemetery": "公墓", "Center": "中心",
    "Certification": "认证", "Channel": "频道", "Chapter": "章节", "Charge": "费用",
    "Chart": "图表", "Check": "检查", "Checkout": "结账", "Chem": "化学", "Chemical": "化学",
    "Chest": "胸围", "Child": "儿童", "Childrens": "儿童", "Chiropractic": "脊柱推拿",
    "Choose": "选择", "Church": "教堂", "Circle": "圆形", "City": "城市", "Civic": "市政",
    "Claim": "声明", "Class": "类", "Classification": "分类", "Clinic": "诊所",
    "Clinical": "临床", "Clip": "片段", "Clothing": "服装", "Club": "俱乐部",
    "Code": "代码", "Coffee": "咖啡", "Collection": "集合", "College": "学院",
    "Comedy": "喜剧", "Comic": "漫画", "Comment": "评论", "Communicate": "沟通",
    "Community": "社区", "Company": "公司", "Compilation": "合辑", "Complete": "完成",
    "Completed": "已完成", "Complex": "综合体", "Composite": "复合", "Compound": "复合",
    "Computer": "计算机", "Condition": "条件/状况", "Configuration": "配置",
    "Confirm": "确认", "Consideration": "注意事项", "Consortium": "联盟",
    "Constraint": "约束", "Consume": "消费", "Contact": "联系", "Contagious": "传染性",
    "Content": "内容", "Continent": "大洲", "Control": "控制", "Convenience": "便利",
    "Conversation": "对话", "Cook": "烹饪", "Coordinates": "坐标", "Corporation": "公司",
    "Correction": "更正", "Cost": "成本", "Country": "国家", "Course": "课程",
    "Courthouse": "法院", "Cover": "封面", "Covid": "新冠", "Create": "创建",
    "Creative": "创作", "Credential": "资质", "Credit": "信用", "Crematorium": "火葬场",
    "Critic": "影评/书评", "Cross": "交叉", "Css": "CSS", "Currency": "货币",
    "Customer": "客户",
    "Dance": "舞蹈", "Data": "数据", "Database": "数据库", "Dataset": "数据集",
    "Date": "日期", "Day": "日", "Dealer": "经销商", "Deactivate": "停用",
    "Defence": "国防", "Defined": "定义", "Delete": "删除", "Delivered": "已送达",
    "Delivery": "配送", "Demand": "需求", "Demo": "演示", "Dental": "牙科",
    "Dentist": "牙医", "Depart": "出发", "Department": "百货/部门", "Deposit": "存款",
    "Dermatologic": "皮肤科", "Dermatology": "皮肤科", "Description": "描述",
    "Desktop": "桌面", "Details": "详情", "Device": "设备", "Diabetic": "糖尿病",
    "Diagnostic": "诊断", "Diet": "饮食", "Dietary": "膳食", "Digital": "数字",
    "Direction": "方向", "Disagree": "反对", "Discontinued": "已停产", "Discount": "折扣",
    "Discover": "发现", "Discussion": "讨论", "Disease": "疾病", "Dislike": "踩/不喜欢",
    "Distance": "距离", "Distillery": "酿酒厂", "Distribution": "分发", "District": "区",
    "Doctor": "医生", "Document": "文档", "Donate": "捐赠", "Dose": "剂量",
    "Double": "双盲", "Download": "下载", "Draw": "绘画", "Drawing": "绘图",
    "Drink": "饮品", "Drive": "驱动", "Drug": "药物", "Dry": "干洗", "Duration": "时长",
    "Eat": "进食", "EBook": "电子书", "Education": "教育", "Educational": "教育",
    "Effectiveness": "有效性", "Electrician": "电工", "Electronics": "电子产品",
    "Elementary": "小学", "Email": "电子邮件", "Embassy": "大使馆", "Emergency": "急救",
    "Employee": "员工", "Employer": "雇主", "Employment": "雇佣", "End": "结束",
    "Endocrine": "内分泌", "Endorse": "背书", "Energy": "能量", "Engine": "引擎",
    "Enhanced": "增强", "Entertainment": "娱乐", "Entity": "实体", "Entry": "入口",
    "Enumeration": "枚举", "Episode": "剧集", "Equipment": "设备", "Establishment": "场所",
    "Event": "活动", "Evidence": "证据", "Exchange": "兑换", "Exercise": "运动",
    "Exhibition": "展览", "Facility": "设施", "Factor": "因素", "Failed": "失败",
    "False": "假", "Fast": "快餐", "Fee": "费用", "Feed": "订阅源", "Female": "女性",
    "Festival": "节日", "Film": "电影", "Financial": "金融", "Find": "查找",
    "Fire": "消防", "Flight": "航班", "Float": "浮点", "Floor": "楼层", "Florist": "花店",
    "Follow": "关注", "Food": "食品", "Foot": "脚", "Format": "格式", "Forum": "论坛",
    "Four": "四轮", "Free": "免费", "Friday": "星期五", "Front": "前轮", "Fuel": "燃料",
    "Full": "全", "Funding": "资助", "Funeral": "殡仪", "Furniture": "家具",
    "Gallery": "画廊", "Game": "游戏", "Garden": "花园", "Gas": "加油",
    "Gastroenterologic": "肠胃科", "Gated": "封闭式", "Gender": "性别", "Gene": "基因",
    "General": "通用", "Genetic": "遗传", "Geo": "地理", "Geriatric": "老年医学",
    "Give": "赠送", "Gluten": "无麸质", "Golf": "高尔夫", "Goods": "商品",
    "Government": "政府", "Grant": "资助", "Graphic": "图像", "Grocery": "杂货",
    "Group": "组", "Guide": "指南", "Guideline": "指南", "Gym": "健身房",
    "Gynecologic": "妇科",
    "Hackathon": "黑客松", "Hair": "美发", "Halal": "清真", "Hall": "大厅", "Hand": "手",
    "Hardcover": "精装", "Hardware": "五金", "Hazard": "危害", "Head": "头",
    "Health": "健康", "Healthcare": "医疗保健", "Hematologic": "血液科", "High": "高",
    "Hindu": "印度教", "Hip": "臀围", "Hobby": "爱好", "Hold": "保留", "Home": "家居",
    "Homeopathic": "顺势疗法", "Hospital": "医院", "Hostel": "青旅", "Hotel": "酒店",
    "Hour": "小时", "Hours": "时间", "House": "住宅", "How": "操作", "Human": "人类",
    "Hypertext": "超文本",
    "Ice": "冰", "Identifier": "标识符", "Ignore": "忽略", "Image": "图片",
    "Imaging": "影像", "In": "在", "Income": "收入", "Individual": "个体",
    "Infectious": "传染病", "Inform": "通知", "Information": "信息", "Ingredient": "成分",
    "Ingredients": "配料", "Inseam": "内缝", "Insert": "插入", "Install": "安装",
    "Instance": "实例", "Insurance": "保险", "Intangible": "无形", "Integer": "整数",
    "Interact": "交互", "Interaction": "互动", "Internal": "内科", "Internet": "互联网",
    "Inventory": "库存", "Investment": "投资", "Invite": "邀请", "Invoice": "发票",
    "Ios": "iOS", "Issue": "期号", "Item": "条目",
    "Jewelry": "珠宝", "Job": "职位", "Join": "加入", "Joint": "关节", "Journal": "期刊",
    "Kosher": "洁食",
    "Lab": "实验室", "Laboratory": "实验室", "Lake": "湖泊", "Land": "土地",
    "Landform": "地貌", "Landmarks": "地标", "Language": "语言", "Learning": "学习",
    "Leave": "离开", "Legal": "法律", "Legislation": "法规", "Leisure": "休闲",
    "Lend": "出借", "Length": "长度", "Level": "级别", "Library": "图书馆",
    "License": "许可", "Life": "生命", "Lifestyle": "生活方式", "Ligament": "韧带",
    "Like": "点赞", "Limited": "限量", "Line": "线路", "Link": "链接", "Liquor": "酒类",
    "List": "列表", "Listen": "收听", "Literary": "文学", "Live": "直播", "Living": "生活",
    "Loan": "贷款", "Local": "本地", "Location": "地点", "Locker": "储物柜",
    "Locksmith": "锁匠", "Lodging": "住宿", "Lose": "失败", "Low": "低", "Lymphatic": "淋巴",
    "Male": "男性", "Man": "男", "Manuscript": "手稿", "Map": "地图", "Marry": "结婚",
    "Mass": "质量", "Material": "材料", "Math": "数学", "Max": "最大", "Measurement": "测量",
    "Media": "媒体", "Medical": "医疗", "Medicine": "医学", "Meeting": "会议",
    "Member": "成员", "Membership": "会员", "Mens": "男士", "Menu": "菜单",
    "Merchant": "商家", "Message": "消息", "Meta": "元", "Method": "方法",
    "Micro": "微", "Middle": "中学", "Midwifery": "助产", "Min": "最小", "Mixed": "混合",
    "Mobile": "移动", "Mode": "模式", "Model": "模型", "Molecular": "分子",
    "Monday": "星期一", "Monetary": "货币", "Money": "资金", "Mortgage": "抵押贷款",
    "Mosque": "清真寺", "Motel": "汽车旅馆", "Motorcycle": "摩托车", "Motorized": "机动",
    "Mountain": "山脉", "Move": "移动", "Movie": "电影", "Moving": "搬家",
    "Multi": "多", "Muscle": "肌肉", "Musculoskeletal": "肌肉骨骼", "Museum": "博物馆",
    "Music": "音乐",
    "Nail": "美甲", "Natural": "自然", "Neck": "颈围", "Nerve": "神经",
    "Neurologic": "神经科", "New": "新", "News": "新闻", "Newspaper": "报纸",
    "Night": "夜", "NightClub": "夜店", "No": "无", "Non": "非", "Not": "未",
    "Notary": "公证", "Note": "笔记", "Number": "数值", "Nursing": "护理",
    "Nutrition": "营养",
    "Object": "对象", "Observational": "观察性", "Obstetric": "产科", "Occupation": "职业",
    "Occupational": "职业", "Ocean": "海洋", "Offer": "报价", "Office": "办公",
    "Offline": "线下", "Official": "官方", "Oncologic": "肿瘤科", "Online": "在线",
    "Open": "开放", "Opening": "营业", "Opinion": "观点", "Optician": "眼镜店",
    "Optometric": "验光", "Order": "订单", "Organization": "组织", "Organize": "组织",
    "Original": "原始", "Osteopathic": "整骨", "Otolaryngologic": "耳鼻喉科",
    "Out": "缺货", "Outlet": "奥特莱斯", "Overview": "概览", "Ownership": "所有权",
    "Package": "包裹", "Page": "页面", "Paint": "绘画", "Painting": "画作",
    "Palliative": "姑息", "Paperback": "平装", "Parcel": "快递", "Parent": "父级",
    "Park": "公园", "Parking": "停车", "Part": "部分", "Pathology": "病理学",
    "Patient": "患者", "Pawn": "典当", "Pay": "支付", "Payment": "支付",
    "Pediatric": "儿科", "Pending": "待定", "People": "人群", "Percutaneous": "经皮",
    "Perform": "表演", "Performance": "演出", "Performing": "表演", "Periodical": "期刊",
    "Permit": "许可证", "Person": "人物", "Pet": "宠物", "Pharmacy": "药房",
    "Phase": "阶段", "Photograph": "照片", "Photography": "摄影", "Physical": "物理/身体",
    "Physician": "医师", "Physiotherapy": "理疗", "Pickup": "自提", "Place": "地点",
    "Plan": "计划", "Plastic": "整形", "Platform": "平台", "Play": "游玩/播放",
    "Playground": "游乐场", "Playlist": "播放列表", "Plumber": "水管工", "Podcast": "播客",
    "Podiatric": "足科", "Point": "点", "Police": "警察", "Policy": "政策",
    "Political": "政治", "Pond": "池塘", "Pool": "泳池", "Post": "邮政/发布",
    "Postal": "邮政", "Poster": "海报", "Posting": "发布", "Postponed": "延期",
    "Potential": "潜在", "Pre": "预", "Pregnancy": "孕期", "Prepend": "前置",
    "Preschool": "幼儿园", "Prescription": "处方", "Presentation": "演示文稿",
    "Prevention": "预防", "Price": "价格", "Primary": "初级", "Print": "印刷",
    "Procedure": "程序/手术", "Processing": "处理", "Product": "产品", "Production": "制作",
    "Professional": "专业", "Profile": "资料", "Program": "项目", "Project": "项目",
    "Pronounceable": "可发音", "Property": "属性/房产", "Protein": "蛋白质",
    "Psychiatric": "精神科", "Public": "公共", "Publication": "出版物", "Pulmonary": "肺科",
    "Purchase": "购买",
    "Qualitative": "定性", "Quantitative": "量化", "Quantity": "物理量", "Question": "问题",
    "Quiz": "测验", "Quote": "报价",
    "Radiation": "放疗", "Radio": "广播电台", "Radiography": "放射摄影", "Rail": "铁路",
    "Range": "范围", "Rating": "评分", "React": "响应", "Read": "阅读",
    "Real": "房地产", "Rear": "后轮", "Receive": "接收", "Recipe": "菜谱",
    "Recommendation": "推荐", "Record": "记录", "Recording": "录音", "Recruiting": "招募中",
    "Recycling": "回收", "Reference": "参考", "Refund": "退款", "Refurbished": "翻新",
    "Register": "注册", "Reimbursement": "报销", "Reject": "拒绝", "Related": "相关",
    "Release": "发行", "Religious": "宗教", "Remix": "混音", "Renal": "肾脏科",
    "Rent": "租赁", "Rental": "租赁", "Repair": "维修", "Repayment": "还款",
    "Replace": "替换", "Reply": "回复", "Report": "报告", "Reportage": "报道",
    "Rescheduled": "改期", "Research": "研究", "Researcher": "研究员", "Reservation": "预订",
    "Reserve": "预订", "Reservoir": "水库", "Residence": "住宅", "Resort": "度假村",
    "Resource": "资源", "Respiratory": "呼吸科", "Response": "响应", "Restaurant": "餐厅",
    "Restricted": "受限", "Results": "结果", "Resume": "恢复", "Retail": "零售",
    "Return": "退货", "Review": "评论", "Rheumatologic": "风湿科", "Right": "权利",
    "Risks": "风险", "River": "河流", "Role": "角色", "Roofing": "屋顶工程",
    "Room": "房间", "Rule": "规则", "Rv": "房车",
    "Safety": "安全", "Sale": "促销", "Salon": "沙龙", "Satirical": "讽刺",
    "Saturday": "星期六", "Schedule": "日程", "Scheduled": "已排期", "Scholarly": "学术",
    "School": "学校", "Science": "科学", "Score": "分数", "Screening": "筛查",
    "Sculpture": "雕塑", "Sea": "海洋", "Search": "搜索", "Season": "季",
    "Seat": "座位", "Section": "章节", "Security": "安全", "Self": "自助",
    "Sell": "销售", "Send": "发送", "Sequence": "序列", "Series": "系列",
    "Server": "服务器", "Service": "服务", "Setting": "场景", "Shape": "形状",
    "Share": "分享", "Sheet": "表单/乐谱", "Shipping": "配送", "Shoe": "鞋履",
    "Shop": "商店", "Shopping": "购物", "Short": "短篇", "Side": "副", "Sign": "体征",
    "Single": "单", "Site": "站点", "Size": "尺码", "Ski": "滑雪", "Sleeve": "袖长",
    "Social": "社交", "Software": "软件", "Sold": "售罄", "Solve": "求解",
    "Sound": "音效", "Soundtrack": "原声带", "Source": "来源", "Spa": "水疗",
    "Space": "空间", "Speakable": "可朗读", "Special": "特别", "Specialty": "专科",
    "Specification": "规范", "Speech": "言语", "Spoken": "口语", "Sport": "运动",
    "Sporting": "体育用品", "Sports": "体育", "Stadium": "体育场", "Stage": "阶段",
    "Standard": "标准", "State": "州/省", "Statement": "声明", "Station": "车站",
    "Statistical": "统计", "Status": "状态", "Step": "步骤", "Steering": "转向",
    "Store": "商店", "Story": "故事", "Strength": "力量", "Structure": "结构",
    "Structured": "结构化", "Study": "研究", "Style": "风格", "Sub": "子",
    "Subscribe": "订阅", "Substance": "物质", "Subway": "地铁", "Suite": "套房",
    "Summary": "摘要", "Sunday": "星期日", "Superficial": "体表", "Supplement": "补充剂",
    "Supply": "耗材", "Surgical": "外科", "Suspended": "暂停", "Syllabus": "大纲",
    "Symptom": "症状", "Synagogue": "犹太教堂", "System": "系统",
    "Table": "表格", "Take": "获取", "Tattoo": "纹身", "Tax": "税务", "Taxi": "出租车",
    "Taxon": "分类单元", "Team": "团队", "Tech": "技术", "Television": "电视",
    "Temple": "寺庙", "Tennis": "网球", "Term": "术语", "Terminated": "已终止",
    "Test": "检测", "Text": "文本", "Theater": "剧院", "Therapy": "治疗",
    "Thesis": "学位论文", "Thing": "事物", "Thursday": "星期四", "Ticket": "门票",
    "Tie": "平局", "Tier": "等级", "Time": "时间", "Tip": "小费/提示", "Tire": "轮胎",
    "Tobacco": "烟草", "To": "到", "Tool": "工具", "Tourist": "旅游", "Town": "城镇",
    "Toxicologic": "毒理学", "Toy": "玩具", "Track": "追踪/音轨", "Trade": "交易",
    "Traditional": "传统", "Train": "火车", "Trained": "训练", "Transfer": "转移",
    "Transit": "公交", "Travel": "旅行", "Treatment": "治疗", "Trial": "试验",
    "Trip": "行程", "True": "真", "Tuesday": "星期二", "Type": "类型",
    "Ultrasound": "超声", "Un": "取消", "Unit": "单位", "University": "大学",
    "Unregister": "注销", "Update": "更新", "Url": "网址", "Urologic": "泌尿科",
    "Usage": "用法", "Use": "使用", "Used": "二手", "User": "用户",
    "Vacation": "度假", "Value": "值", "Variable": "变量", "Vegan": "纯素",
    "Vegetarian": "素食", "Vehicle": "车辆", "Vein": "静脉", "Vessel": "血管",
    "Veterinary": "兽医", "Video": "视频", "View": "查看", "Vinyl": "黑胶",
    "Virtual": "虚拟", "Virus": "病毒", "Visual": "视觉", "Vital": "生命体征",
    "Volcano": "火山", "Vote": "投票",
    "Waist": "腰围", "Want": "想要", "Warranty": "保修", "Wash": "清洗", "Watch": "观看",
    "Water": "水域", "Waterfall": "瀑布", "Wear": "穿着", "Wearable": "可穿戴",
    "Web": "网页", "Wednesday": "星期三", "Weight": "重量", "Western": "西医",
    "Wheel": "轮", "Wholesale": "批发", "Win": "获胜", "Winery": "酒庄",
    "Withdrawn": "已撤回", "Women": "女士", "Work": "作品/工作", "Worker": "工作者",
    "Workers": "工会", "Write": "撰写", "X": "X", "XRay": "X光", "Zoo": "动物园",
    "Frequency": "频率", "Permission": "权限", "Consumption": "能耗", "Node": "节点",
    "Efficiency": "能效", "Population": "群体", "Observation": "观测", "Funder": "资助方",
    "Billing": "账单", "Subscription": "订阅", "Satellite": "卫星", "Streaming": "流媒体",
    "Student": "学生", "Teacher": "教师", "Driver": "司机", "Passenger": "乘客",
    "Guest": "宾客", "Host": "主办方", "Transmission": "变速箱", "Hybrid": "混动",
    "Electric": "电动", "Diesel": "柴油", "Gasoline": "汽油", "Geospatial": "地理空间",
    "Geometry": "几何", "Polygon": "多边形", "Shape": "形状", "Contact": "联系",
    "Audience": "受众", "Merchant": "商家", "Return": "退货", "Shipping": "物流",
    "Quantity": "量化", "Defined": "预定义", "Category": "分类", "Code": "代码",
    "Unit": "单位", "Rating": "评分", "Aggregate": "聚合", "Warranty": "保修",
    "Scope": "范围", "Promise": "承诺", "Seat": "座位", "Ticket": "票务",
    "Trip": "行程", "Boat": "轮渡", "Bus": "巴士", "Train": "列车", "Flight": "航班",
    "Tourist": "旅游", "Attraction": "景点", "Destination": "目的地",
}


def split_pascal(name: str):
    """Split PascalCase/acronyms into tokens cleanly."""
    tokens = re.findall(r"3D|XPath|FAQ|QA|NGO|TV|URL|CSS|API|CDCPMD|EBook|HVAC|ISBN|MRI|CT|PET|RV|XRay|[A-Z][a-z]+|[A-Z]+(?=[A-Z][a-z]|\b)|[0-9]+|[a-z]+", name)
    return tokens or [name]


def auto_zh_label(name: str, kind: str) -> str:
    if name in CURATED_ZH:
        return CURATED_ZH[name]["zh"]
    tokens = split_pascal(name)
    translated = []
    hits = 0
    for tok in tokens:
        if tok in TOKEN_ZH:
            translated.append(TOKEN_ZH[tok])
            hits += 1
        elif tok.capitalize() in TOKEN_ZH:
            translated.append(TOKEN_ZH[tok.capitalize()])
            hits += 1
        else:
            translated.append(tok)
    if hits == 0:
        return name
    label = "".join(translated)
    # Clean redundant adjacent duplicates like 活动活动
    label = re.sub(r"(.{2,})\1", r"\1", label)
    if kind == "m" and not label.endswith("枚举值") and not label.endswith("状态") and not label.endswith("类型"):
        return label
    return label


def clean_comment(raw) -> str:
    if raw is None:
        return ""
    if isinstance(raw, dict):
        raw = raw.get("@value", "")
    text = str(raw)
    # Normalize escaped newlines
    text = text.replace("\\n", "\n")
    # Convert basic HTML tags in schema.org comments cleanly
    text = re.sub(r"<br\s*/?>", "\n", text, flags=re.I)
    text = re.sub(r"<li>\s*", "\n- ", text, flags=re.I)
    text = re.sub(r"</li>", "", text, flags=re.I)
    text = re.sub(r"</?(ul|ol|p)>", "\n", text, flags=re.I)
    text = re.sub(r"<a\s+[^>]*href=[\"']([^\"']+)[\"'][^>]*>(.*?)</a>", r"[\2](\1)", text, flags=re.I | re.S)
    text = re.sub(r"<code>(.*?)</code>", r"`\1`", text, flags=re.I | re.S)
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def normalize_part(node) -> str:
    part = node.get("schema:isPartOf")
    if isinstance(part, dict):
        pid = part.get("@id", "")
    elif isinstance(part, list) and part:
        pid = part[0].get("@id", "") if isinstance(part[0], dict) else str(part[0])
    else:
        pid = ""
    if "pending" in pid:
        return "pending"
    if "health-lifesci" in pid:
        return "health"
    if "bib.schema.org" in pid:
        return "bib"
    if "auto.schema.org" in pid:
        return "auto"
    if "meta.schema.org" in pid:
        return "meta"
    return ""


PART_LABELS = {
    "": "Core 核心词表",
    "pending": "Pending 候选扩展",
    "health": "Health & Life Sciences 医疗生命科学扩展",
    "bib": "Bib 出版书目扩展",
    "auto": "Auto 汽车行业扩展",
    "meta": "Meta 元数据扩展",
}


def build():
    with open(JSONLD_PATH, "r", encoding="utf-8") as f:
        raw = json.load(f)
    with open(FULL_HTML_PATH, "r", encoding="utf-8") as f:
        full_html = f.read()

    zh_trans = {}
    if os.path.exists(ZH_TRANS_PATH):
        with open(ZH_TRANS_PATH, "r", encoding="utf-8") as f:
            zh_trans = json.load(f)

    graph = raw["@graph"]
    nodes = {}
    for n in graph:
        nid = n.get("@id", "")
        if nid.startswith("schema:"):
            nodes[nid.replace("schema:", "")] = n

    # Exact set of items from https://schema.org/docs/full.html
    full_links = {m for m in re.findall(r'href="/([A-Za-z0-9_]+)"', full_html) if m in nodes}

    # Classify items
    types_raw = {}
    children_map = defaultdict(set)

    # First identify all Enumeration classes (descendants of Enumeration)
    def get_direct_superclasses(tid):
        n = nodes[tid]
        sc = n.get("rdfs:subClassOf")
        sclist = sc if isinstance(sc, list) else ([sc] if sc else [])
        res = []
        for x in sclist:
            if isinstance(x, dict) and x.get("@id", "").startswith("schema:"):
                pid = x["@id"].replace("schema:", "")
                if pid in full_links:
                    res.append(pid)
        return res

    # Compute ancestors to know which classes inherit from Enumeration
    ancestor_cache = {}
    def get_ancestors(tid, seen=None):
        if tid in ancestor_cache:
            return ancestor_cache[tid]
        if seen is None:
            seen = set()
        if tid in seen:
            return set()
        seen.add(tid)
        n = nodes[tid]
        t = n.get("@type")
        tlist = t if isinstance(t, list) else [t]
        parents = []
        if "rdfs:Class" in tlist:
            parents = get_direct_superclasses(tid)
            if "schema:DataType" in tlist and not parents and tid != "DataType":
                parents = ["DataType"]
        else:
            for x in tlist:
                if x and x.startswith("schema:"):
                    pid = x.replace("schema:", "")
                    if pid in full_links:
                        parents.append(pid)
        anc = set(parents)
        for p in parents:
            anc |= get_ancestors(p, seen.copy())
        ancestor_cache[tid] = anc
        return anc

    for tid in sorted(full_links):
        n = nodes[tid]
        t = n.get("@type")
        tlist = t if isinstance(t, list) else [t]
        anc = get_ancestors(tid)

        if tid == "DataType" or "schema:DataType" in tlist or "DataType" in anc:
            if "rdfs:Class" in tlist:
                kind = "d"
            else:
                kind = "m"  # True, False
        elif "rdfs:Class" in tlist:
            if tid == "Enumeration" or "Enumeration" in anc:
                kind = "e"
            else:
                kind = "c"
        else:
            kind = "m"

        # Parents in hierarchy tree
        if "rdfs:Class" in tlist:
            parents = get_direct_superclasses(tid)
            if "schema:DataType" in tlist and not parents and tid != "DataType":
                parents = ["DataType"]
        else:
            parents = [x.replace("schema:", "") for x in tlist if x and x.startswith("schema:") and x.replace("schema:", "") in full_links]

        parents = sorted(set(parents))
        for p in parents:
            children_map[p].add(tid)

        sup = n.get("schema:supersededBy")
        sup_id = ""
        if isinstance(sup, dict):
            sup_id = sup.get("@id", "").replace("schema:", "")
        elif isinstance(sup, list) and sup:
            sup_id = sup[0].get("@id", "").replace("schema:", "")

        types_raw[tid] = {
            "k": kind,
            "p": parents,
            "part": normalize_part(n),
            "desc": clean_comment(n.get("rdfs:comment", "")),
            "sup": sup_id,
        }

    # Build Properties map + ownProps + incoming references (usedBy)
    props_out = {}
    own_props = defaultdict(list)
    used_by = defaultdict(list)  # targetType -> list of [domainType, propName]

    for pid, n in sorted(nodes.items()):
        t = n.get("@type")
        tlist = t if isinstance(t, list) else [t]
        if "rdf:Property" not in tlist:
            continue

        def extract_refs(field):
            val = n.get(field)
            vlist = val if isinstance(val, list) else ([val] if val else [])
            out = []
            for x in vlist:
                if isinstance(x, dict) and x.get("@id", "").startswith("schema:"):
                    ref = x["@id"].replace("schema:", "")
                    if ref in full_links:
                        out.append(ref)
            return sorted(set(out))

        domains = extract_refs("schema:domainIncludes")
        ranges = extract_refs("schema:rangeIncludes")
        if not domains and not ranges:
            continue

        p_desc = clean_comment(n.get("rdfs:comment", ""))
        p_obj = {
            "d": p_desc,
            "r": ranges,
        }
        if p_desc and p_desc in zh_trans:
            p_obj["dz"] = zh_trans[p_desc]
        ppart = normalize_part(n)
        if ppart:
            p_obj["part"] = ppart
        sup = n.get("schema:supersededBy")
        if isinstance(sup, dict) and sup.get("@id"):
            p_obj["sup"] = sup["@id"].replace("schema:", "")
        props_out[pid] = p_obj

        for dom in domains:
            own_props[dom].append(pid)
        for rng in ranges:
            for dom in domains:
                used_by[rng].append([dom, pid])

    # Sort and attach children, ownProps, usedBy, Chinese labels & explanations
    # Priority order for incoming references so most recognizable parent types come first
    PRIORITY_OWNERS = {
        "Thing": 1, "CreativeWork": 2, "Article": 3, "Product": 4, "Offer": 5,
        "Organization": 6, "LocalBusiness": 7, "Person": 8, "Place": 9, "Event": 10,
        "WebPage": 11, "WebSite": 12, "Review": 13, "JobPosting": 14, "Course": 15,
        "Recipe": 16, "Action": 17, "Service": 18, "Order": 19, "Reservation": 20,
    }

    types_out = {}
    for tid in sorted(full_links):
        info = types_raw[tid]
        kind = info["k"]
        parents = info["p"]
        ch = sorted(children_map.get(tid, set()))
        op = sorted(set(own_props.get(tid, [])))
        zh = auto_zh_label(tid, kind)

        # Build incoming references (for enum members, inherit from parent enum type if direct empty)
        refs = list(used_by.get(tid, []))
        if kind == "m" and not refs:
            for par in parents:
                refs.extend(used_by.get(par, []))
        # Deduplicate & prioritize
        seen_ref = set()
        unique_refs = []
        for dom, prop in refs:
            key = (dom, prop)
            if key not in seen_ref:
                seen_ref.add(key)
                unique_refs.append([dom, prop])
        unique_refs.sort(key=lambda pair: (PRIORITY_OWNERS.get(pair[0], 99), pair[0], pair[1]))
        unique_refs = unique_refs[:24]

        # Build Chinese explanation
        curated = CURATED_ZH.get(tid)
        if curated and curated.get("zhDesc"):
            zh_desc = curated["zhDesc"]
        else:
            part_label = PART_LABELS.get(info["part"], "Core 核心词表")
            parent_text = "、".join(f"{p}（{auto_zh_label(p, types_raw[p]['k'])}）" for p in parents) if parents else "根类型"
            if kind == "m":
                zh_desc = f"属于枚举类 {parent_text} 的标准预定义取值（归属 {part_label}）。在 JSON-LD 中不作为独立 @type 使用，而是以完整链接 \"https://schema.org/{tid}\" 填入对应属性值中。"
            elif kind == "e":
                zh_desc = f"继承自 {parent_text} 的标准枚举集合（归属 {part_label}），用于规范相关属性的可选固定取值。当前包含 {len(ch)} 个枚举项/子枚举。"
            elif kind == "d":
                zh_desc = f"继承自 {parent_text} 的基础数据类型（归属 {part_label}），用于约束 Schema.org 属性的字面量值格式。"
            else:
                sub_note = f"其下进一步细分了 {len(ch)} 个更具体的子类型，标注时若存在更贴合的子类请优先选用。" if ch else "属于末端具体实体类型，可直接作为 @type 标注对应内容。"
                prop_note = f"自身新增定义 {len(op)} 个专属属性，并继承父类全部属性。" if op else "复用并继承父类的全部属性集合，用于提供更精确的语义分类。"
                zh_desc = f"继承自 {parent_text} 的实体类型（归属 {part_label}）。{prop_note}{sub_note}"

        entry = {
            "k": kind,
            "p": parents,
            "zh": zh,
            "zhDesc": zh_desc,
            "d": info["desc"],
        }
        if info["desc"] and info["desc"] in zh_trans:
            entry["dz"] = zh_trans[info["desc"]]
        if ch:
            entry["ch"] = ch
        if op:
            entry["op"] = op
        if unique_refs:
            entry["u"] = unique_refs
        if info["part"]:
            entry["part"] = info["part"]
        if info["sup"]:
            entry["sup"] = info["sup"]
        if curated and curated.get("seo"):
            entry["seo"] = curated["seo"]
        if curated and curated.get("rec"):
            entry["rec"] = curated["rec"]

        types_out[tid] = entry

    payload = {
        "meta": {
            "version": "Schema.org Latest (Current)",
            "totalTypes": len(types_out),
            "classCount": sum(1 for v in types_out.values() if v["k"] in ("c", "e")),
            "enumClassCount": sum(1 for v in types_out.values() if v["k"] == "e"),
            "enumMemberCount": sum(1 for v in types_out.values() if v["k"] == "m"),
            "dataTypeCount": sum(1 for v in types_out.values() if v["k"] == "d"),
            "propertyCount": len(props_out),
            "roots": ["Thing", "DataType"],
        },
        "types": types_out,
        "props": props_out,
    }

    os.makedirs(OUT_DIR, exist_ok=True)
    with open(OUT_JS_PATH, "w", encoding="utf-8") as f:
        f.write("window.SCHEMA_ORG_DATA = ")
        json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))
        f.write(";\n")

    size_kb = os.path.getsize(OUT_JS_PATH) / 1024
    print(f"Built {OUT_JS_PATH} ({size_kb:.1f} KB)")
    print("Meta:", json.dumps(payload["meta"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    build()
