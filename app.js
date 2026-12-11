(function () {
  "use strict";

  const DATA = window.SCHEMA_ORG_DATA;
  if (!DATA || !DATA.types) {
    document.getElementById("detail-view").innerHTML =
      '<div class="empty-state">数据文件 data/schema-data.js 未正确加载。</div>';
    return;
  }

  const TYPES = DATA.types;
  const PROPS = DATA.props;
  const META = DATA.meta;
  const ALL_TYPE_IDS = Object.keys(TYPES).sort();

  const KIND_LABELS = {
    c: "实体类型",
    e: "枚举类型",
    m: "枚举取值",
    d: "基础数据类型",
  };

  const PART_LABELS = {
    "": "Core 核心",
    pending: "Pending 候选",
    health: "Health 医疗",
    bib: "Bib 出版",
    auto: "Auto 汽车",
    meta: "Meta 元数据",
  };

  const POPULAR_TYPES = [
    { id: "Article", hint: "文章 / 新闻 / 博客父类" },
    { id: "BlogPosting", hint: "个人或技术博客单篇文章" },
    { id: "Product", hint: "电商商品与价格库存摘要" },
    { id: "Offer", hint: "价格、币种与库存销售方案" },
    { id: "LocalBusiness", hint: "本地门店地址与营业时间" },
    { id: "Organization", hint: "企业官网品牌与 Logo" },
    { id: "Person", hint: "作者、创始人与个人资料" },
    { id: "Event", hint: "线上线下活动与票务信息" },
    { id: "FAQPage", hint: "官方常见问题问答页" },
    { id: "BreadcrumbList", hint: "搜索结果面包屑路径" },
    { id: "Recipe", hint: "美食菜谱、耗时与热量" },
    { id: "JobPosting", hint: "招聘岗位与薪资详情" },
    { id: "SoftwareApplication", hint: "软件与 App 评分价格" },
    { id: "VideoObject", hint: "视频缩略图与时长标注" },
    { id: "Course", hint: "线上线下课程与开班" },
    { id: "Dataset", hint: "科研与开放数据集检索" },
  ];

  /* =========================================================
     Precomputed Graph Utilities (Ancestors, Branches, Props)
     ========================================================= */
  const ancestorPathsCache = new Map();
  const ancestorsSetCache = new Map();
  const branchesCache = new Map();
  const propGroupsCache = new Map();
  const descendantCountCache = new Map();

  function getAncestorPaths(id, visiting) {
    if (ancestorPathsCache.has(id)) return ancestorPathsCache.get(id);
    const seen = visiting || new Set();
    if (seen.has(id)) return [[id]];
    const t = TYPES[id];
    if (!t || !t.p || t.p.length === 0) {
      const res = [[id]];
      ancestorPathsCache.set(id, res);
      return res;
    }
    const nextSeen = new Set(seen);
    nextSeen.add(id);
    const paths = [];
    for (const parent of t.p) {
      const parentPaths = getAncestorPaths(parent, nextSeen);
      for (const pp of parentPaths) {
        paths.push([...pp, id]);
      }
    }
    ancestorPathsCache.set(id, paths);
    return paths;
  }

  function getAncestorsOrdered(id) {
    if (ancestorsSetCache.has(id)) return ancestorsSetCache.get(id);
    // BFS from id upward so closest parents come first
    const ordered = [];
    const visited = new Set([id]);
    const queue = [...(TYPES[id]?.p || [])];
    while (queue.length > 0) {
      const cur = queue.shift();
      if (visited.has(cur) || !TYPES[cur]) continue;
      visited.add(cur);
      ordered.push(cur);
      for (const p of TYPES[cur].p || []) {
        if (!visited.has(p)) queue.push(p);
      }
    }
    ancestorsSetCache.set(id, ordered);
    return ordered;
  }

  function getBranches(id) {
    if (branchesCache.has(id)) return branchesCache.get(id);
    const paths = getAncestorPaths(id);
    const set = new Set();
    for (const path of paths) {
      if (path[0] === "DataType") {
        set.add("DataType");
      } else if (path[0] === "Thing") {
        if (path.length >= 2) set.add(path[1]);
        else set.add("Thing");
      }
    }
    branchesCache.set(id, set);
    return set;
  }

  function getPropertyGroups(id) {
    if (propGroupsCache.has(id)) return propGroupsCache.get(id);
    const t = TYPES[id];
    if (!t || t.k === "m" || t.k === "d") {
      propGroupsCache.set(id, []);
      return [];
    }
    const chain = [id, ...getAncestorsOrdered(id)];
    const seenProps = new Set();
    const groups = [];
    for (const owner of chain) {
      const op = TYPES[owner]?.op || [];
      const list = [];
      for (const propName of op) {
        if (!seenProps.has(propName) && PROPS[propName]) {
          seenProps.add(propName);
          list.push(propName);
        }
      }
      if (list.length > 0) {
        groups.push({ owner, isOwn: owner === id, props: list });
      }
    }
    propGroupsCache.set(id, groups);
    return groups;
  }

  function getTotalPropertyCount(id) {
    const groups = getPropertyGroups(id);
    let n = 0;
    for (const g of groups) n += g.props.length;
    return n;
  }

  function getDescendantCount(id, visiting) {
    if (descendantCountCache.has(id)) return descendantCountCache.get(id);
    const seen = visiting || new Set();
    if (seen.has(id)) return 0;
    const ch = TYPES[id]?.ch;
    if (!ch || ch.length === 0) {
      descendantCountCache.set(id, 0);
      return 0;
    }
    const unique = new Set();
    const stack = [...ch];
    while (stack.length > 0) {
      const cur = stack.pop();
      if (unique.has(cur) || cur === id) continue;
      unique.add(cur);
      const sub = TYPES[cur]?.ch;
      if (sub) {
        for (const s of sub) stack.push(s);
      }
    }
    descendantCountCache.set(id, unique.size);
    return unique.size;
  }

  // Build search index once
  const SEARCH_INDEX = ALL_TYPE_IDS.map((id) => {
    const t = TYPES[id];
    return {
      id,
      idLow: id.toLowerCase(),
      zhLow: (t.zh || "").toLowerCase(),
      descLow: ((t.zhDesc || "") + " " + (t.dz || "") + " " + (t.d || "")).toLowerCase(),
      ownPropsLow: (t.op || []).join(" ").toLowerCase(),
    };
  });

  /* =========================================================
     Safe HTML & Schema Comment Formatter
     ========================================================= */
  function escapeHtml(str) {
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function stripSchemaMarkup(raw) {
    if (!raw) return "";
    return String(raw)
      .replace(/\[\[([A-Za-z0-9_]+)\]\]/g, "$1")
      .replace(/\[([^\]]+)\]\((?:https?:\/\/|\/)[^\s)]+\)/g, "$1")
      .replace(/`+/g, "")
      .replace(/\s+/g, " ")
      .trim();
  }

  function formatSchemaText(raw) {
    if (!raw) return "";
    let s = escapeHtml(raw);
    // Markdown links [text](url) including relative /docs/... links
    s = s.replace(
      /\[([^\]]+)\]\(((?:https?:\/\/|\/)[^\s)]+)\)/g,
      (_, label, href) => {
        const resolved = href.startsWith("/") ? `https://schema.org${href}` : href;
        return `<a href="${resolved}" target="_blank" rel="noopener noreferrer">${label}</a>`;
      }
    );
    // Schema.org wiki links [[Term]]
    s = s.replace(/\[\[([A-Za-z0-9_]+)\]\]/g, (_, term) => {
      if (TYPES[term]) {
        return `<a href="#${term}" class="inline-schema-link" data-type-link="${term}">${term}</a>`;
      }
      return `<code>${term}</code>`;
    });
    // Triple or single backtick code spans
    s = s.replace(/```([^`]+)```/g, "<code>$1</code>");
    s = s.replace(/`([^`]+)`/g, "<code>$1</code>");
    return s;
  }

  /* =========================================================
     Live JSON-LD & Microdata Example Generator
     ========================================================= */
  function sampleValueForProperty(propName, typeId) {
    const p = PROPS[propName];
    const ranges = p ? p.r : [];
    const low = propName.toLowerCase();

    // High-signal property-specific realistic values
    if (propName === "name" || propName === "headline" || propName === "title") {
      return `示例 ${TYPES[typeId]?.zh || typeId}`;
    }
    if (propName === "alternateName") return `${typeId} 别名`;
    if (propName === "description" || propName === "abstract" || propName === "text" || propName === "reviewBody") {
      return `关于此 ${TYPES[typeId]?.zh || typeId} 的简要文字说明，内容应与页面可见文本一致。`;
    }
    if (propName === "url" || propName === "mainEntityOfPage" || propName === "contentUrl" || propName === "embedUrl" || propName === "thumbnailUrl" || propName === "hasMenu" || propName === "webFeed") {
      return `https://example.com/${typeId.toLowerCase()}`;
    }
    if (propName === "sameAs") return ["https://www.wikidata.org/wiki/Q42"];
    if (propName === "image") return "https://example.com/images/cover.jpg";
    if (propName === "logo") {
      return { "@type": "ImageObject", url: "https://example.com/images/logo.png" };
    }
    if (propName === "inLanguage") return "zh-CN";
    if (propName === "sku") return "SKU-2026-001";
    if (propName === "isbn") return "978-7-111-12345-6";
    if (propName === "price" || propName === "lowPrice") return "199.00";
    if (propName === "highPrice") return "399.00";
    if (propName === "priceCurrency" || propName === "currency") return "CNY";
    if (propName === "priceRange") return "¥¥";
    if (propName === "telephone") return "+86-10-88886666";
    if (propName === "email") return "contact@example.com";
    if (propName === "servesCuisine") return ["川菜", "中餐"];
    if (propName === "keywords") return "示例关键词, Schema.org";
    if (propName === "availability") return "https://schema.org/InStock";
    if (propName === "itemCondition") return "https://schema.org/NewCondition";
    if (propName === "eventStatus") return "https://schema.org/EventScheduled";
    if (propName === "eventAttendanceMode") return "https://schema.org/OfflineEventAttendanceMode";
    if (propName === "employmentType") return "FULL_TIME";
    if (propName === "operatingSystem") return "Android, iOS, Web";
    if (propName === "applicationCategory") return "DeveloperApplication";
    if (propName === "proficiencyLevel") return "Intermediate";
    if (propName === "dependencies") return "Node.js 20+";
    if (propName === "streetAddress") return "建国门外大街 1 号";
    if (propName === "addressLocality") return "北京市";
    if (propName === "addressRegion") return "北京";
    if (propName === "postalCode") return "100020";
    if (propName === "addressCountry" || propName === "applicableCountry") return "CN";
    if (propName === "latitude") return 39.9042;
    if (propName === "longitude") return 116.4074;
    if (propName === "opens") return "09:00";
    if (propName === "closes") return "21:00";
    if (propName === "dayOfWeek") return ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"];
    if (propName === "ratingValue") return "4.8";
    if (propName === "bestRating") return "5";
    if (propName === "worstRating") return "1";
    if (propName === "reviewCount" || propName === "ratingCount" || propName === "answerCount" || propName === "upvoteCount" || propName === "offerCount" || propName === "position" || propName === "numberOfItems") {
      return propName === "position" ? 1 : 128;
    }
    if (propName === "duration" || propName === "prepTime" || propName === "cookTime" || propName === "totalTime" || propName === "timeRequired") {
      return "PT30M";
    }
    if (propName === "datePublished" || propName === "dateModified" || propName === "datePosted" || propName === "dateCreated" || propName === "priceValidUntil" || propName === "validThrough") {
      return "2026-12-11";
    }
    if (propName === "startDate" || propName === "uploadDate" || propName === "departureTime") {
      return "2026-12-20T14:00:00+08:00";
    }
    if (propName === "endDate" || propName === "arrivalTime") {
      return "2026-12-20T17:00:00+08:00";
    }
    if (propName === "itemListElement") {
      if (typeId === "BreadcrumbList") {
        return [
          { "@type": "ListItem", position: 1, name: "首页", item: "https://example.com/" },
          { "@type": "ListItem", position: 2, name: "文档中心", item: "https://example.com/docs" },
        ];
      }
      return [
        { "@type": "ListItem", position: 1, name: "条目一", url: "https://example.com/item-1" },
        { "@type": "ListItem", position: 2, name: "条目二", url: "https://example.com/item-2" },
      ];
    }
    if (propName === "mainEntity" && (typeId === "FAQPage" || typeId === "QAPage")) {
      return [
        {
          "@type": "Question",
          name: "这里填写具体的常见问题？",
          acceptedAnswer: {
            "@type": "Answer",
            text: "这里填写页面上可见的完整解答内容。",
          },
        },
      ];
    }
    if (propName === "recipeIngredient") return ["鸡胸肉 300g", "橄榄油 1 汤匙", "黑胡椒适量"];
    if (propName === "recipeInstructions" || propName === "step") {
      return [
        { "@type": "HowToStep", name: "第一步", text: "准备材料并完成前置处理。" },
        { "@type": "HowToStep", name: "第二步", text: "按照说明完成核心步骤。" },
      ];
    }
    if (propName === "potentialAction" && typeId === "WebSite") {
      return {
        "@type": "SearchAction",
        target: {
          "@type": "EntryPoint",
          urlTemplate: "https://example.com/search?q={search_term_string}",
        },
        "query-input": "required name=search_term_string",
      };
    }
    if (propName === "address") {
      return {
        "@type": "PostalAddress",
        streetAddress: "建国门外大街 1 号",
        addressLocality: "北京市",
        addressRegion: "北京",
        postalCode: "100020",
        addressCountry: "CN",
      };
    }
    if (propName === "geo") {
      return { "@type": "GeoCoordinates", latitude: 39.9042, longitude: 116.4074 };
    }
    if (propName === "openingHoursSpecification") {
      return {
        "@type": "OpeningHoursSpecification",
        dayOfWeek: ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"],
        opens: "09:00",
        closes: "21:00",
      };
    }
    if (propName === "offers") {
      return {
        "@type": "Offer",
        price: "199.00",
        priceCurrency: "CNY",
        availability: "https://schema.org/InStock",
        url: "https://example.com/product",
      };
    }
    if (propName === "aggregateRating") {
      return { "@type": "AggregateRating", ratingValue: "4.8", reviewCount: "126" };
    }
    if (propName === "reviewRating") {
      return { "@type": "Rating", ratingValue: "5", bestRating: "5" };
    }
    if (propName === "author" || propName === "creator") {
      return { "@type": "Person", name: "张明", url: "https://example.com/author/zhangming" };
    }
    if (propName === "publisher" || propName === "provider" || propName === "organizer" || propName === "hiringOrganization" || propName === "seller") {
      return { "@type": "Organization", name: "示例机构", url: "https://example.com" };
    }
    if (propName === "brand") {
      return { "@type": "Brand", name: "示例品牌" };
    }
    if (propName === "contactPoint") {
      return { "@type": "ContactPoint", telephone: "+86-400-800-8888", contactType: "customer service" };
    }
    if (propName === "location" || propName === "jobLocation") {
      return {
        "@type": "Place",
        name: "示例场馆 / 办公地点",
        address: {
          "@type": "PostalAddress",
          addressLocality: "上海市",
          addressCountry: "CN",
        },
      };
    }
    if (propName === "baseSalary") {
      return {
        "@type": "MonetaryAmount",
        currency: "CNY",
        value: { "@type": "QuantitativeValue", minValue: 20000, maxValue: 35000, unitText: "MONTH" },
      };
    }
    if (propName === "target") {
      return { "@type": "EntryPoint", urlTemplate: "https://example.com/action" };
    }
    if (propName === "query-input") return "required name=search_term_string";

    // Infer from expected rangeIncludes
    if (ranges.includes("Boolean")) return true;
    if (ranges.includes("DateTime")) return "2026-12-11T10:00:00+08:00";
    if (ranges.includes("Date")) return "2026-12-11";
    if (ranges.includes("Time")) return "09:00:00";
    if (ranges.includes("Duration")) return "PT1H";
    if (ranges.includes("Integer")) return 10;
    if (ranges.includes("Number") || ranges.includes("Float")) return 4.5;
    if (ranges.includes("URL") && !ranges.includes("Text")) return `https://example.com/${propName}`;

    // Check if range is an Enumeration class with concrete members
    for (const r of ranges) {
      const rt = TYPES[r];
      if (rt && rt.k === "e" && rt.ch && rt.ch.length > 0) {
        const firstMember = rt.ch.find((c) => TYPES[c]?.k === "m");
        if (firstMember) return `https://schema.org/${firstMember}`;
      }
    }

    if (ranges.includes("Text")) return `示例 ${propName}`;

    // Nested object fallback
    const firstObj = ranges.find((r) => TYPES[r] && TYPES[r].k === "c");
    if (firstObj) {
      return { "@type": firstObj, name: `示例 ${TYPES[firstObj].zh || firstObj}` };
    }
    if (low.includes("url")) return "https://example.com";
    return `示例 ${propName}`;
  }

  function getCandidateBuilderProps(typeId) {
    const t = TYPES[typeId];
    if (!t || t.k !== "c") return { defaults: [], options: [] };
    const groups = getPropertyGroups(typeId);
    const allAvail = [];
    for (const g of groups) {
      for (const p of g.props) allAvail.push(p);
    }

    const defaults = [];
    const addDefault = (p) => {
      if (!defaults.includes(p) && (allAvail.includes(p) || p === "query-input")) {
        defaults.push(p);
      }
    };

    if (t.rec && t.rec.length > 0) {
      for (const p of t.rec) addDefault(p);
    } else {
      // Pick up to 5 own properties + essential inherited properties
      const own = t.op || [];
      for (const p of own.slice(0, 5)) addDefault(p);
      const anc = getAncestorsOrdered(typeId);
      const essentials = ["name", "description", "url"];
      if (anc.includes("CreativeWork") || typeId === "CreativeWork") {
        essentials.push("author", "datePublished");
      }
      if (anc.includes("Place") || anc.includes("LocalBusiness")) {
        essentials.push("address", "telephone");
      }
      if (anc.includes("Event")) {
        essentials.push("startDate", "location");
      }
      if (anc.includes("Product")) {
        essentials.push("brand", "offers");
      }
      if (anc.includes("Action")) {
        essentials.push("target", "object");
      }
      for (const p of essentials) {
        if (defaults.length < 7) addDefault(p);
      }
    }

    // Build picker list: defaults first, then remaining own props, then helpful inherited props (max 18)
    const options = [...defaults];
    for (const p of t.op || []) {
      if (!options.includes(p) && options.length < 18) options.push(p);
    }
    for (const p of ["name", "description", "url", "image", "sameAs", "identifier", "alternateName"]) {
      if (!options.includes(p) && allAvail.includes(p) && options.length < 18) {
        options.push(p);
      }
    }
    return { defaults, options };
  }

  function buildJsonLdObject(typeId, selectedProps) {
    const t = TYPES[typeId];
    if (t.k === "m") {
      // Enum member: show inside a host entity
      const ref = (t.u && t.u[0]) || null;
      if (ref) {
        return {
          "@context": "https://schema.org",
          "@type": ref[0],
          name: `示例 ${TYPES[ref[0]]?.zh || ref[0]}`,
          [ref[1]]: `https://schema.org/${typeId}`,
        };
      }
      const parentEnum = (t.p && t.p[0]) || "Enumeration";
      return {
        "@context": "https://schema.org",
        "@type": "Thing",
        name: "示例实体",
        additionalType: `https://schema.org/${typeId}`,
        description: `作为 ${parentEnum} 枚举属性的值使用`,
      };
    }

    if (t.k === "e") {
      // Enum class: show picking its first concrete member inside host entity
      const firstMember = (t.ch || []).find((c) => TYPES[c]?.k === "m") || `${typeId}Value`;
      const ref = (t.u && t.u[0]) || null;
      if (ref) {
        return {
          "@context": "https://schema.org",
          "@type": ref[0],
          name: `示例 ${TYPES[ref[0]]?.zh || ref[0]}`,
          [ref[1]]: `https://schema.org/${firstMember}`,
        };
      }
      return {
        "@context": "https://schema.org",
        "@type": "Thing",
        name: "示例实体",
        description: `将 ${typeId} 下的具体枚举成员 URL 作为属性值填入，例如 https://schema.org/${firstMember}`,
      };
    }

    if (t.k === "d") {
      // DataType: show concrete literal inside host entity
      const literalMap = {
        Boolean: true,
        Date: "2026-12-11",
        DateTime: "2026-12-11T20:00:00+08:00",
        Time: "09:30:00",
        Number: 99.5,
        Integer: 42,
        Float: 4.85,
        Text: "示例纯文本内容",
        URL: "https://example.com/resource",
        CssSelectorType: ".article-summary",
        XPathType: "/html/head/title",
        PronounceableText: "Schema.org",
        Duration: "PT45M",
        Distance: "12 km",
        Mass: "500 g",
        Energy: "240 calories",
        Quantity: "100 units",
      };
      const ref = (t.u && t.u[0]) || ["Thing", "description"];
      return {
        "@context": "https://schema.org",
        "@type": ref[0],
        name: `示例 ${TYPES[ref[0]]?.zh || ref[0]}`,
        [ref[1]]: typeId in literalMap ? literalMap[typeId] : `示例 ${typeId} 值`,
      };
    }

    // Class ('c')
    const obj = {
      "@context": "https://schema.org",
      "@type": typeId,
    };
    const propsToUse = selectedProps && selectedProps.length > 0 ? selectedProps : ["name", "description", "url"];
    for (const propName of propsToUse) {
      obj[propName] = sampleValueForProperty(propName, typeId);
    }
    return obj;
  }

  function buildMicrodataHtml(typeId, selectedProps) {
    const t = TYPES[typeId];
    if (t.k === "m" || t.k === "e") {
      const member = t.k === "m" ? typeId : ((t.ch || []).find((c) => TYPES[c]?.k === "m") || typeId);
      const ref = (t.u && t.u[0]) || ["Offer", "availability"];
      return `<div itemscope itemtype="https://schema.org/${ref[0]}">\n  <span itemprop="name">示例 ${TYPES[ref[0]]?.zh || ref[0]}</span>\n  <link itemprop="${ref[1]}" href="https://schema.org/${member}">\n</div>`;
    }
    if (t.k === "d") {
      const obj = buildJsonLdObject(typeId);
      const keys = Object.keys(obj).filter((k) => !k.startsWith("@") && k !== "name");
      const k = keys[0] || "description";
      return `<div itemscope itemtype="https://schema.org/${obj["@type"]}">\n  <span itemprop="name">${obj.name}</span>\n  <meta itemprop="${k}" content="${obj[k]}">\n</div>`;
    }
    const obj = buildJsonLdObject(typeId, selectedProps);
    const lines = [`<div itemscope itemtype="https://schema.org/${typeId}">`];
    for (const [k, v] of Object.entries(obj)) {
      if (k.startsWith("@")) continue;
      if (typeof v === "string" && v.startsWith("https://")) {
        lines.push(`  <link itemprop="${k}" href="${v}">`);
      } else if (typeof v === "object" && v !== null && !Array.isArray(v) && v["@type"]) {
        lines.push(`  <div itemprop="${k}" itemscope itemtype="https://schema.org/${v["@type"]}">`);
        for (const [sk, sv] of Object.entries(v)) {
          if (sk.startsWith("@") || typeof sv === "object") continue;
          lines.push(`    <span itemprop="${sk}">${sv}</span>`);
        }
        lines.push("  </div>");
      } else if (Array.isArray(v)) {
        const first = v[0];
        if (typeof first === "string") {
          lines.push(`  <span itemprop="${k}">${v.join("、")}</span>`);
        } else {
          lines.push(`  <!-- ${k} 数组项可使用多个 itemprop="${k}" 标签重复声明 -->`);
        }
      } else {
        lines.push(`  <span itemprop="${k}">${v}</span>`);
      }
    }
    lines.push("</div>");
    return lines.join("\n");
  }

  function highlightJsonLd(scriptString) {
    const escaped = escapeHtml(scriptString);
    return escaped.replace(
      /(&quot;(?:\\.|[^&]|&(?!quot;))*&quot;)(\s*:)?|\b(true|false|null)\b|\b(-?\d+(?:\.\d+)?)\b/g,
      (match, str, colon, bool, num) => {
        if (str) {
          if (colon) return `<span class="tok-key">${str}</span>${colon}`;
          return `<span class="tok-str">${str}</span>`;
        }
        if (bool) return `<span class="tok-bool">${bool}</span>`;
        if (num) return `<span class="tok-num">${num}</span>`;
        return match;
      }
    );
  }

  /* =========================================================
     Application State
     ========================================================= */
  const state = {
    currentType: "Thing",
    mode: "detail", // 'detail' | 'directory'
    activeTab: "usage", // 'usage' | 'properties' | 'relations'
    codeFormat: "jsonld", // 'jsonld' | 'microdata'
    selectedBuilderProps: [],
    propScope: "all", // 'own' | 'all'
    propLang: "both", // 'both' | 'zh'
    propFilter: "",
    dirOrder: "tree", // 'tree' | 'alpha'
    filterKind: "all",
    filterBranch: "all",
    filterPart: "all",
    searchQuery: "",
    expandedNodes: new Set(["Thing", "DataType"]),
    dropdownActiveIdx: -1,
  };

  /* =========================================================
     DOM References
     ========================================================= */
  const el = {
    searchInput: document.getElementById("global-search"),
    searchDropdown: document.getElementById("search-dropdown"),
    filterKind: document.getElementById("filter-kind"),
    filterBranch: document.getElementById("filter-branch"),
    filterPart: document.getElementById("filter-part"),
    sidebarStatus: document.getElementById("sidebar-status"),
    treeContainer: document.getElementById("tree-container"),
    detailView: document.getElementById("detail-view"),
    directoryView: document.getElementById("directory-view"),
    mainPane: document.getElementById("main-content"),
    sidebar: document.getElementById("sidebar"),
    drawerBackdrop: document.getElementById("drawer-backdrop"),
    mobileMenuBtn: document.getElementById("mobile-menu-btn"),
    themeToggle: document.getElementById("theme-toggle"),
    toast: document.getElementById("toast"),
    btnExpandAll: document.getElementById("btn-expand-all"),
    btnCollapseAll: document.getElementById("btn-collapse-all"),
    btnLocateCurrent: document.getElementById("btn-locate-current"),
  };

  /* =========================================================
     Filtering Logic
     ========================================================= */
  function matchesFilters(id, qLow) {
    const t = TYPES[id];
    if (!t) return false;
    if (state.filterKind !== "all" && t.k !== state.filterKind) return false;
    if (state.filterPart !== "all") {
      const part = t.part || "core";
      if (part !== state.filterPart) return false;
    }
    if (state.filterBranch !== "all") {
      const branches = getBranches(id);
      if (!branches.has(state.filterBranch)) return false;
    }
    if (qLow) {
      const item = SEARCH_INDEX.find((x) => x.id === id);
      if (
        !item.idLow.includes(qLow) &&
        !item.zhLow.includes(qLow) &&
        !item.descLow.includes(qLow) &&
        !item.ownPropsLow.includes(qLow)
      ) {
        return false;
      }
    }
    return true;
  }

  function hasActiveFilter() {
    return (
      state.filterKind !== "all" ||
      state.filterBranch !== "all" ||
      state.filterPart !== "all" ||
      state.searchQuery.trim().length > 0
    );
  }

  function computeMatchingSet() {
    const qLow = state.searchQuery.trim().toLowerCase();
    const matched = new Set();
    for (const item of SEARCH_INDEX) {
      if (matchesFilters(item.id, qLow)) {
        matched.add(item.id);
      }
    }
    return matched;
  }

  /* =========================================================
     Sidebar Tree Renderer
     ========================================================= */
  const CHEVRON_SVG =
    '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="9 18 15 12 9 6"/></svg>';

  function renderTree() {
    const filtering = hasActiveFilter();
    const matched = filtering ? computeMatchingSet() : null;

    // If filtering, find all ancestors of matched nodes so the tree path stays intact
    const visibleSet = new Set();
    if (filtering) {
      for (const id of matched) {
        visibleSet.add(id);
        for (const anc of getAncestorsOrdered(id)) {
          visibleSet.add(anc);
        }
      }
    }

    const totalMatched = filtering ? matched.size : META.totalTypes;
    el.sidebarStatus.textContent = filtering
      ? `筛选命中 ${totalMatched.toLocaleString()} / ${META.totalTypes.toLocaleString()} 项`
      : `完整收录 ${META.totalTypes.toLocaleString()} 项（${META.classCount} 类 · ${META.enumMemberCount} 枚举值 · ${META.dataTypeCount} 数据类型）`;

    const rows = [];
    const autoExpand = filtering && totalMatched <= 160;

    function walk(id, depth, pathKey, ancestorsInPath) {
      if (filtering && !visibleSet.has(id)) return;
      if (ancestorsInPath.has(id)) return;
      const t = TYPES[id];
      if (!t) return;

      const allChildren = t.ch || [];
      const visibleChildren = filtering
        ? allChildren.filter((cid) => visibleSet.has(cid))
        : allChildren;
      const hasChildren = visibleChildren.length > 0;
      const isOpen = hasChildren && (autoExpand || state.expandedNodes.has(id));
      const isSelected = id === state.currentType;
      const isDirectMatch = !filtering || matched.has(id);

      rows.push({
        id,
        depth,
        pathKey,
        hasChildren,
        isOpen,
        isSelected,
        isDirectMatch,
        kind: t.k,
        zh: t.zh,
        childCount: hasChildren ? visibleChildren.length : 0,
      });

      if (isOpen) {
        const nextAnc = new Set(ancestorsInPath);
        nextAnc.add(id);
        for (const cid of visibleChildren) {
          walk(cid, depth + 1, `${pathKey}/${cid}`, nextAnc);
        }
      }
    }

    for (const rootId of META.roots) {
      walk(rootId, 0, rootId, new Set());
    }

    if (rows.length === 0) {
      el.treeContainer.innerHTML =
        '<div class="empty-state">没有符合当前筛选条件的类型，请清空筛选后重试。</div>';
      return;
    }

    const htmlParts = [];
    for (let i = 0; i < rows.length; i++) {
      const r = rows[i];
      const padLeft = 6 + r.depth * 15;
      // Only defer items strictly below initial fold (index >= 28) per modern-web-guidance
      const deferClass = i >= 28 ? " is-deferred" : "";
      const selectedClass = r.isSelected ? " is-selected" : "";
      const dimStyle = !r.isDirectMatch ? ' style="opacity:0.62"' : "";
      const toggleHtml = r.hasChildren
        ? `<button type="button" class="tree-toggle${r.isOpen ? " is-open" : ""}" data-toggle-node="${r.id}" aria-label="${r.isOpen ? "折叠" : "展开"} ${r.id}" aria-expanded="${r.isOpen}">${CHEVRON_SVG}</button>`
        : `<span class="tree-toggle-spacer" aria-hidden="true">${r.kind === "m" ? "·" : ""}</span>`;
      const countHtml = r.hasChildren ? `<span class="tree-count">${r.childCount}</span>` : "";
      const codePrefix = r.kind === "m" ? '<span class="tree-enum-marker" title="枚举取值">#</span>' : "";

      htmlParts.push(
        `<div class="tree-row${selectedClass}${deferClass}" style="padding-inline-start:${padLeft}px" data-node-id="${r.id}">` +
          toggleHtml +
          `<a href="#${r.id}" class="tree-link" data-select-node="${r.id}"${dimStyle}>` +
          `<span class="tree-label-group"><span class="tree-code">${codePrefix}${escapeHtml(r.id)}</span>` +
          `<span class="tree-zh">${escapeHtml(r.zh)}</span></span>` +
          countHtml +
          `</a></div>`
      );
    }
    el.treeContainer.innerHTML = htmlParts.join("");
  }

  /* =========================================================
     Type Detail & Interactive Usage Workbench Renderer
     ========================================================= */
  function getUsageStepsHtml(typeId) {
    const t = TYPES[typeId];
    if (t.k === "m") {
      const parent = (t.p && t.p[0]) || "Enumeration";
      const ref = t.u && t.u[0];
      const refHint = ref
        ? `最常填入 <code>${ref[0]}.${ref[1]}</code> 等属性中`
        : `填入期望类型为 <code>${parent}</code> 的属性中`;
      return `
        <ol class="usage-steps">
          <li><strong>切勿单独作为顶层 <code>@type</code></strong>：<code>${escapeHtml(typeId)}</code> 是枚举类 <a href="#${parent}" class="inline-schema-link" data-type-link="${parent}">${parent}</a> 下的预定义标准取值。</li>
          <li><strong>填入完整 Schema.org URL</strong>：${refHint}，取值为 <code>"https://schema.org/${escapeHtml(typeId)}"</code>（在 JSON-LD 中也可简写，但官方和 Google 推荐完整 https 链接）。</li>
          <li><strong>验证一致性</strong>：确保枚举状态（例如有货/缺货、按期/取消）与页面上用户实际看到的状态实时同步。</li>
        </ol>`;
    }
    if (t.k === "e") {
      const firstMember = (t.ch || []).find((c) => TYPES[c]?.k === "m");
      return `
        <ol class="usage-steps">
          <li><strong>选择具体枚举项</strong>：<code>${escapeHtml(typeId)}</code> 是一个枚举类型集合，实际标注时应从“继承树与关联类型”标签页中挑选其下具体的枚举成员${firstMember ? `（例如 <a href="#${firstMember}" class="inline-schema-link" data-type-link="${firstMember}">${firstMember}</a>）` : ""}。</li>
          <li><strong>作为属性取值写入</strong>：将所选枚举成员的完整 URL（如 <code>"https://schema.org/${firstMember || typeId}"</code>）写入接受 <code>${escapeHtml(typeId)}</code> 的属性字段。</li>
          <li><strong>确认宿主实体</strong>：查看下方“作为属性值使用”列表，了解哪些实体类型的属性支持接收此枚举。</li>
        </ol>`;
    }
    if (t.k === "d") {
      return `
        <ol class="usage-steps">
          <li><strong>按规范格式填写字面量</strong>：<code>${escapeHtml(typeId)}</code> 是基础数据类型，不会单独作为 <code>@type</code> 使用，而是直接作为属性的值出现。</li>
          <li><strong>避免混入非标准符号</strong>：日期与时长需严格遵循 ISO 8601（如 <code>YYYY-MM-DD</code>、<code>PT30M</code>），数值与布尔类型直接使用原生 JSON 格式。</li>
          <li><strong>查看适用属性</strong>：下方列出了期望接收 <code>${escapeHtml(typeId)}</code> 的常见属性示例。</li>
        </ol>`;
    }
    const subHint =
      t.ch && t.ch.length > 0
        ? `当前类型下还有 ${t.ch.length} 个更细分的子类型，若页面内容与某个子类更精确匹配，优先选用该子类。`
        : `当前类型为具体末端实体类型，可直接作为 <code>"@type": "${escapeHtml(typeId)}"</code> 标注页面主体。`;
    return `
      <ol class="usage-steps">
        <li><strong>确认类型精确度</strong>：${subHint}</li>
        <li><strong>嵌入 JSON-LD 代码</strong>：在下方勾选页面实际具备的属性，将生成的 <code>&lt;script type="application/ld+json"&gt;</code> 放入 HTML 的 <code>&lt;head&gt;</code> 或 <code>&lt;body&gt;</code> 中（优先推荐 JSON-LD，无需改动页面 DOM）。</li>
        <li><strong>确保可见内容一致并验证</strong>：结构化数据中的所有字段必须与网页可见内容一致，上线前使用下方 Schema Markup Validator 或 Google 富媒体测试工具校验。</li>
      </ol>`;
  }

  function renderCodeOutput(typeId) {
    const codeEl = document.getElementById("generated-code");
    if (!codeEl) return;
    if (state.codeFormat === "jsonld") {
      const obj = buildJsonLdObject(typeId, state.selectedBuilderProps);
      const rawJson = JSON.stringify(obj, null, 2);
      const fullSnippet = `<script type="application/ld+json">\n${rawJson}\n</script>`;
      codeEl.dataset.rawCode = fullSnippet;
      codeEl.innerHTML =
        `<span class="tok-punct">&lt;script type=</span><span class="tok-str">"application/ld+json"</span><span class="tok-punct">&gt;</span>\n` +
        highlightJsonLd(rawJson) +
        `\n<span class="tok-punct">&lt;/script&gt;</span>`;
    } else {
      const htmlSnippet = buildMicrodataHtml(typeId, state.selectedBuilderProps);
      codeEl.dataset.rawCode = htmlSnippet;
      codeEl.textContent = htmlSnippet;
    }
  }

  function renderPropertiesTabContent(typeId) {
    const container = document.getElementById("props-tab-body");
    if (!container) return;
    const t = TYPES[typeId];
    if (t.k === "m" || t.k === "d") {
      container.innerHTML = `<p class="section-lead"><code>${escapeHtml(typeId)}</code> 属于${KIND_LABELS[t.k]}，本身不定义独立属性。请查看“使用方法与代码”中的宿主属性引用方式。</p>`;
      return;
    }

    const groups = getPropertyGroups(typeId);
    const filteredGroups = [];
    const q = state.propFilter.trim().toLowerCase();

    for (const g of groups) {
      if (state.propScope === "own" && !g.isOwn) continue;
      const matchedProps = g.props.filter((pname) => {
        if (!q) return true;
        const p = PROPS[pname];
        return (
          pname.toLowerCase().includes(q) ||
          (p.dz || "").toLowerCase().includes(q) ||
          (p.d || "").toLowerCase().includes(q) ||
          (p.r || []).some((r) => r.toLowerCase().includes(q))
        );
      });
      if (matchedProps.length > 0) {
        filteredGroups.push({ ...g, props: matchedProps });
      }
    }

    if (filteredGroups.length === 0) {
      const msg =
        state.propScope === "own" && (t.op || []).length === 0
          ? `${typeId} 没有新增专属属性，全部属性均继承自父类。可切换到“包含全部继承属性”查看完整字段。`
          : "没有匹配该筛选词的属性。";
      container.innerHTML = `<div class="empty-state">${escapeHtml(msg)}</div>`;
      return;
    }

    const parts = [];
    for (const g of filteredGroups) {
      const captionId = `cap-${g.owner}`;
      const ownerZh = TYPES[g.owner]?.zh || "";
      const headingLabel = g.isOwn
        ? `自有专属属性（由 ${g.owner} 定义）`
        : `继承自 <a href="#${g.owner}" data-type-link="${g.owner}">${g.owner}</a>${ownerZh ? `（${escapeHtml(ownerZh)}）` : ""}`;

      const rowsHtml = g.props
        .map((pname) => {
          const p = PROPS[pname];
          const rangesHtml = (p.r || [])
            .map((r) => `<a href="#${r}" data-type-link="${r}">${escapeHtml(r)}</a>`)
            .join(" / ");
          const partNote = p.part ? `<span class="ext-note">(${PART_LABELS[p.part] || p.part})</span>` : "";
          const zhHtml = p.dz
            ? `<div class="desc-zh">${formatSchemaText(p.dz)}</div>`
            : "";
          const enHtml =
            !p.dz || state.propLang === "both"
              ? `<div class="desc-en">${formatSchemaText(p.d)}</div>`
              : "";
          return (
            `<tr>` +
            `<th scope="row">${escapeHtml(pname)}${partNote}</th>` +
            `<td class="range-cell">${rangesHtml || "Text"}</td>` +
            `<td class="desc-cell">${zhHtml}${enHtml}</td>` +
            `</tr>`
          );
        })
        .join("");

      parts.push(
        `<section class="prop-group">` +
          `<div class="prop-group-heading"><span>${headingLabel}</span><span class="prop-group-count">${g.props.length} 个属性</span></div>` +
          `<div tabindex="0" role="region" aria-labelledby="${captionId}" class="table-wrapper">` +
          `<table class="schema-table">` +
          `<caption id="${captionId}" class="sr-only">${escapeHtml(g.owner)} 的属性清单</caption>` +
          `<thead><tr><th scope="col">属性名</th><th scope="col">期望值类型</th><th scope="col">官方说明</th></tr></thead>` +
          `<tbody>${rowsHtml}</tbody>` +
          `</table></div></section>`
      );
    }
    container.innerHTML = parts.join("");
  }

  function renderDetailView(typeId) {
    const t = TYPES[typeId];
    if (!t) return;

    // Reset builder selections for the newly opened type
    const candidate = getCandidateBuilderProps(typeId);
    state.selectedBuilderProps = [...candidate.defaults];
    state.propFilter = "";
    state.propScope = (t.op && t.op.length > 0) ? "all" : "all";

    const paths = getAncestorPaths(typeId);
    const totalProps = getTotalPropertyCount(typeId);
    const ownPropCount = (t.op || []).length;
    const inheritedPropCount = Math.max(0, totalProps - ownPropCount);
    const directChildren = t.ch || [];
    const descCount = getDescendantCount(typeId);

    // Breadcrumbs HTML
    const breadcrumbsHtml = paths
      .map((path) => {
        const crumbs = path
          .map((node, idx) => {
            if (idx === path.length - 1) {
              return `<span>${escapeHtml(node)}</span>`;
            }
            return `<a href="#${node}" data-type-link="${node}">${escapeHtml(node)}</a>`;
          })
          .join('<span class="breadcrumb-sep" aria-hidden="true">/</span>');
        return `<div class="breadcrumb-line">${crumbs}</div>`;
      })
      .join("");

    // Meta line (clean typographic hierarchy, no decorative chips/badges)
    const metaItems = [
      `<span class="meta-item">分类：<span class="detail-meta-strong">${KIND_LABELS[t.k]}</span></span>`,
      `<span class="meta-item">词表：<span class="detail-meta-strong">${PART_LABELS[t.part || ""]}</span></span>`,
    ];
    if (t.k === "c" || t.k === "e") {
      metaItems.push(`<span class="meta-item">属性：<span class="detail-meta-strong">${ownPropCount}</span> 专属 / <span class="detail-meta-strong">${inheritedPropCount}</span> 继承</span>`);
    }
    if (directChildren.length > 0) {
      metaItems.push(`<span class="meta-item">子项：<span class="detail-meta-strong">${directChildren.length}</span> 直接（共 ${descCount} 项）</span>`);
    }
    if (t.p && t.p.length > 1) {
      metaItems.push(`<span class="meta-item">多继承：<span class="detail-meta-strong">${t.p.join(" + ")}</span></span>`);
    }

    // Callouts (SEO tip / Superseded warning)
    const seoHtml = t.seo
      ? `<div class="callout"><strong>SEO 与富媒体提示：</strong>${escapeHtml(t.seo)}</div>`
      : "";
    const supHtml = t.sup
      ? `<div class="callout callout-warn"><strong>替代提示：</strong>Schema.org 建议优先使用 <a href="#${t.sup}" class="inline-schema-link" data-type-link="${t.sup}">${escapeHtml(t.sup)}</a> 替代当前类型。</div>`
      : "";

    // Popular quick jump only on root Thing so opening view is immediately rich & navigable
    const popularHtml =
      typeId === "Thing"
        ? `<section class="popular-section">
            <h2 class="section-h2">常用高频类型速达</h2>
            <p class="section-lead">Schema.org 共收录 ${META.totalTypes.toLocaleString()} 个条目。可直接在左侧层级树展开浏览，或点击下方网站开发与 SEO 最常使用的类型查看完整代码模板：</p>
            <div class="popular-grid">
              ${POPULAR_TYPES.map(
                (p) =>
                  `<a href="#${p.id}" class="popular-link" data-type-link="${p.id}">` +
                  `<span class="popular-link-code">${p.id}</span>` +
                  `<span class="popular-link-zh">${escapeHtml(TYPES[p.id]?.zh || "")}</span>` +
                  `<span class="popular-link-hint">${escapeHtml(p.hint)}</span></a>`
              ).join("")}
            </div>
          </section>`
        : "";

    // Interactive Property Picker (for Class types)
    const pickerHtml =
      t.k === "c" && candidate.options.length > 0
        ? `<div class="prop-picker">
            <div class="prop-picker-head">
              <span>自定义代码示例字段（勾选后实时更新下方代码）：</span>
              <button type="button" class="text-btn" id="btn-reset-props">恢复默认字段</button>
            </div>
            <div class="prop-picker-list" id="prop-picker-list">
              ${candidate.options
                .map((p) => {
                  const checked = state.selectedBuilderProps.includes(p) ? " checked" : "";
                  return `<label class="prop-check"><input type="checkbox" value="${escapeHtml(p)}"${checked}><span>${escapeHtml(p)}</span></label>`;
                })
                .join("")}
            </div>
          </div>`
        : "";

    // Incoming references ("Used as property value")
    const usedBy = t.u || [];
    const usedByHtml =
      usedBy.length > 0
        ? `<section>
            <h3 class="sub-h3">作为属性值嵌套使用（被哪些类型引用）</h3>
            <p class="section-lead">除了独立声明外，${escapeHtml(typeId)} 还可直接作为以下属性的值嵌套在其他实体中：</p>
            <div class="ref-list">
              ${usedBy
                .map(([owner, prop]) => {
                  const ownerZh = TYPES[owner]?.zh || "";
                  return (
                    `<a href="#${owner}" class="ref-row" data-type-link="${owner}">` +
                    `<span class="ref-code">${escapeHtml(owner)}.<span class="ref-prop">${escapeHtml(prop)}</span></span>` +
                    `<span class="ref-zh">${escapeHtml(ownerZh)}</span></a>`
                  );
                })
                .join("")}
            </div>
          </section>`
        : "";

    // Relations tab: parents, children (or enum members), siblings
    const parents = t.p || [];
    const siblingsSet = new Set();
    for (const par of parents) {
      for (const ch of TYPES[par]?.ch || []) {
        if (ch !== typeId) siblingsSet.add(ch);
      }
    }
    const siblings = Array.from(siblingsSet).sort();

    function renderRelationCards(ids, emptyText) {
      if (!ids || ids.length === 0) {
        return `<p class="section-lead">${escapeHtml(emptyText)}</p>`;
      }
      return `<div class="relation-list">${ids
        .map((rid) => {
          const rt = TYPES[rid];
          if (!rt) return "";
          const subCount = (rt.ch || []).length;
          const metaStr =
            rt.k === "m"
              ? "枚举值"
              : subCount > 0
              ? `${subCount} 子项`
              : `${(rt.op || []).length} 专属属性`;
          return (
            `<a href="#${rid}" class="relation-item" data-type-link="${rid}">` +
            `<div class="relation-top"><span class="relation-code">${escapeHtml(rid)}</span><span class="relation-meta">${metaStr}</span></div>` +
            `<div class="relation-zh">${escapeHtml(rt.zh)}</div>` +
            `<div class="relation-desc">${escapeHtml(stripSchemaMarkup(rt.dz) || rt.zhDesc || rt.d)}</div>` +
            `</a>`
          );
        })
        .join("")}</div>`;
    }

    const childSectionTitle =
      t.k === "e"
        ? `可用枚举取值与子枚举（${directChildren.length} 项）`
        : `直接子类型（${directChildren.length} 项）`;

    const isUsage = state.activeTab === "usage";
    const isProps = state.activeTab === "properties";
    const isRel = state.activeTab === "relations";

    el.detailView.innerHTML = `
      <nav class="breadcrumbs-wrap" aria-label="继承路径">${breadcrumbsHtml}</nav>

      <header class="detail-header">
        <div class="detail-title-row">
          <div class="detail-title-group">
            <h1 class="detail-h1">${escapeHtml(typeId)}</h1>
            <span class="detail-zh-title">${escapeHtml(t.zh)}</span>
          </div>
          <a class="detail-ext-link" href="https://schema.org/${encodeURIComponent(typeId)}" target="_blank" rel="noopener noreferrer">
            查看 schema.org 官方页
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/><polyline points="15 3 21 3 21 9"/><line x1="10" y1="14" x2="21" y2="3"/></svg>
          </a>
        </div>
        <p class="detail-meta-line">${metaItems.join('<span class="dot-sep" aria-hidden="true">·</span>')}</p>
      </header>

      <section class="overview-section" aria-label="类型说明与解释">
        <p class="overview-zh">${escapeHtml(t.zhDesc)}</p>
        ${seoHtml}
        ${supHtml}
        ${
          t.d
            ? `<div class="overview-en-box">
                <p class="overview-en-label">Schema.org 官方说明</p>
                ${t.dz ? `<p class="overview-official-zh">${formatSchemaText(t.dz)}</p>` : ""}
                <p class="overview-official-en">${formatSchemaText(t.d)}</p>
              </div>`
            : ""
        }
      </section>

      ${popularHtml}

      <section class="tabs-section" aria-label="详细资料与使用工作台">
        <div class="tablist" role="tablist" aria-label="类型详情标签页" id="detail-tablist">
          <button type="button" role="tab" class="tab-btn" id="tab-usage" aria-selected="${isUsage}" tabindex="${isUsage ? "0" : "-1"}" data-tab="usage">
            使用方法与代码示例
          </button>
          <button type="button" role="tab" class="tab-btn" id="tab-properties" aria-selected="${isProps}" tabindex="${isProps ? "0" : "-1"}" data-tab="properties">
            属性清单<span class="tab-count">${totalProps}</span>
          </button>
          <button type="button" role="tab" class="tab-btn" id="tab-relations" aria-selected="${isRel}" tabindex="${isRel ? "0" : "-1"}" data-tab="relations">
            继承与关联类型<span class="tab-count">${directChildren.length}</span>
          </button>
        </div>

        <div role="tabpanel" id="panel-usage" aria-labelledby="tab-usage"${isUsage ? "" : ' hidden="until-found"'}>
          <div class="tab-panel-inner">
            <div>
              <h2 class="section-h2">如何使用 ${escapeHtml(typeId)}</h2>
              ${getUsageStepsHtml(typeId)}
            </div>

            <div class="code-workbench">
              <div class="code-toolbar">
                <div class="code-toolbar-left">
                  <div class="segmented" role="radiogroup" aria-label="代码格式切换">
                    <label class="segmented-item">
                      <input type="radio" name="code-format" value="jsonld"${state.codeFormat === "jsonld" ? " checked" : ""}>
                      <span>JSON-LD（推荐）</span>
                    </label>
                    <label class="segmented-item">
                      <input type="radio" name="code-format" value="microdata"${state.codeFormat === "microdata" ? " checked" : ""}>
                      <span>Microdata HTML</span>
                    </label>
                  </div>
                </div>
                <div class="code-toolbar-right">
                  <button type="button" class="primary-btn" id="btn-copy-code">复制代码</button>
                </div>
              </div>
              ${pickerHtml}
              <pre class="code-pre"><code id="generated-code"></code></pre>
              <div class="validator-bar">
                <span>代码在线校验：</span>
                <a href="https://validator.schema.org/" target="_blank" rel="noopener noreferrer">Schema Markup Validator</a>
                <span class="dot-sep" aria-hidden="true">·</span>
                <a href="https://search.google.com/test/rich-results" target="_blank" rel="noopener noreferrer">Google 富媒体搜索结果测试</a>
              </div>
            </div>

            ${usedByHtml}
          </div>
        </div>

        <div role="tabpanel" id="panel-properties" aria-labelledby="tab-properties"${isProps ? "" : ' hidden="until-found"'}>
          <div class="tab-panel-inner">
            <div class="props-toolbar">
              <label class="sr-only" for="prop-filter-input">筛选当前类型的属性</label>
              <input id="prop-filter-input" class="props-search-input" type="search" placeholder="筛选属性名、值类型或中英文说明..." value="${escapeHtml(state.propFilter)}">
              <div class="props-toolbar-controls">
                <div class="segmented" role="radiogroup" aria-label="官方说明语言">
                  <label class="segmented-item">
                    <input type="radio" name="prop-lang" value="both"${state.propLang === "both" ? " checked" : ""}>
                    <span>中英对照</span>
                  </label>
                  <label class="segmented-item">
                    <input type="radio" name="prop-lang" value="zh"${state.propLang === "zh" ? " checked" : ""}>
                    <span>仅中文</span>
                  </label>
                </div>
                <div class="segmented" role="radiogroup" aria-label="属性显示范围">
                  <label class="segmented-item">
                    <input type="radio" name="prop-scope" value="all"${state.propScope === "all" ? " checked" : ""}>
                    <span>全部属性 (${totalProps})</span>
                  </label>
                  <label class="segmented-item">
                    <input type="radio" name="prop-scope" value="own"${state.propScope === "own" ? " checked" : ""}>
                    <span>仅自有属性 (${ownPropCount})</span>
                  </label>
                </div>
              </div>
            </div>
            <div id="props-tab-body"></div>
          </div>
        </div>

        <div role="tabpanel" id="panel-relations" aria-labelledby="tab-relations"${isRel ? "" : ' hidden="until-found"'}>
          <div class="tab-panel-inner">
            <section>
              <h2 class="section-h2">直接父类（${parents.length} 项）</h2>
              ${renderRelationCards(parents, "当前类型为顶层根节点，无上层父类。")}
            </section>
            <section>
              <h2 class="section-h2">${childSectionTitle}</h2>
              ${renderRelationCards(directChildren, "当前为末端类型，无更细分的子类型。")}
            </section>
            <section>
              <h2 class="section-h2">同级关联类型（${siblings.length} 项）</h2>
              ${renderRelationCards(siblings.slice(0, 60), "无其他同级兄弟类型。")}
              ${siblings.length > 60 ? `<p class="section-lead">同级类型共 ${siblings.length} 项，已在上方显示前 60 项，可在左侧目录树查看全部。</p>` : ""}
            </section>
          </div>
        </div>
      </section>
    `;

    renderCodeOutput(typeId);
    renderPropertiesTabContent(typeId);
    bindDetailEvents(typeId);
  }

  function bindDetailEvents(typeId) {
    // Tabs click + keyboard navigation + beforematch sync
    const tablist = document.getElementById("detail-tablist");
    const tabs = Array.from(tablist.querySelectorAll('[role="tab"]'));
    const panels = [
      document.getElementById("panel-usage"),
      document.getElementById("panel-properties"),
      document.getElementById("panel-relations"),
    ];

    function activateTab(tabName, moveFocus) {
      state.activeTab = tabName;
      tabs.forEach((tb) => {
        const active = tb.dataset.tab === tabName;
        tb.setAttribute("aria-selected", String(active));
        tb.tabIndex = active ? 0 : -1;
        if (active && moveFocus) {
          tb.focus();
          tb.scrollIntoView({ block: "nearest", inline: "nearest" });
        }
      });
      panels.forEach((p) => {
        const active = p.id === `panel-${tabName}`;
        if (active) {
          p.removeAttribute("hidden");
        } else {
          p.setAttribute("hidden", "until-found");
        }
      });
    }

    tabs.forEach((tb) => {
      tb.addEventListener("click", () => activateTab(tb.dataset.tab, false));
      tb.addEventListener("keydown", (e) => {
        const idx = tabs.indexOf(tb);
        let next = -1;
        if (e.key === "ArrowRight") next = (idx + 1) % tabs.length;
        else if (e.key === "ArrowLeft") next = (idx - 1 + tabs.length) % tabs.length;
        else if (e.key === "Home") next = 0;
        else if (e.key === "End") next = tabs.length - 1;
        if (next >= 0) {
          e.preventDefault();
          activateTab(tabs[next].dataset.tab, true);
        }
      });
    });

    panels.forEach((p) => {
      p.addEventListener("beforematch", () => {
        const name = p.id.replace("panel-", "");
        activateTab(name, false);
      });
    });

    // Code format switch
    el.detailView.querySelectorAll('input[name="code-format"]').forEach((radio) => {
      radio.addEventListener("change", (e) => {
        state.codeFormat = e.target.value;
        renderCodeOutput(typeId);
      });
    });

    // Copy button
    const copyBtn = document.getElementById("btn-copy-code");
    if (copyBtn) {
      copyBtn.addEventListener("click", async () => {
        const raw = document.getElementById("generated-code")?.dataset.rawCode || "";
        try {
          await navigator.clipboard.writeText(raw);
          showToast("已复制代码示例到剪贴板");
        } catch {
          const ta = document.createElement("textarea");
          ta.value = raw;
          ta.style.position = "fixed";
          ta.style.opacity = "0";
          document.body.appendChild(ta);
          ta.select();
          document.execCommand("copy");
          ta.remove();
          showToast("已复制代码示例到剪贴板");
        }
      });
    }

    // Property picker checkboxes
    const pickerList = document.getElementById("prop-picker-list");
    if (pickerList) {
      pickerList.addEventListener("change", () => {
        state.selectedBuilderProps = Array.from(
          pickerList.querySelectorAll("input:checked")
        ).map((inp) => inp.value);
        renderCodeOutput(typeId);
      });
    }

    const resetBtn = document.getElementById("btn-reset-props");
    if (resetBtn && pickerList) {
      resetBtn.addEventListener("click", () => {
        const defaults = getCandidateBuilderProps(typeId).defaults;
        state.selectedBuilderProps = [...defaults];
        pickerList.querySelectorAll("input").forEach((inp) => {
          inp.checked = defaults.includes(inp.value);
        });
        renderCodeOutput(typeId);
      });
    }

    // Property table filter & scope
    const propFilterInput = document.getElementById("prop-filter-input");
    if (propFilterInput) {
      propFilterInput.addEventListener("input", (e) => {
        state.propFilter = e.target.value;
        renderPropertiesTabContent(typeId);
      });
    }
    el.detailView.querySelectorAll('input[name="prop-scope"]').forEach((radio) => {
      radio.addEventListener("change", (e) => {
        state.propScope = e.target.value;
        renderPropertiesTabContent(typeId);
      });
    });
    el.detailView.querySelectorAll('input[name="prop-lang"]').forEach((radio) => {
      radio.addEventListener("change", (e) => {
        state.propLang = e.target.value;
        renderPropertiesTabContent(typeId);
      });
    });
  }

  /* =========================================================
     Mode B: Full Annotated Directory (Upgraded full.html)
     ========================================================= */
  function renderDirectoryView() {
    const filtering = hasActiveFilter();
    const matched = filtering ? computeMatchingSet() : null;
    const rows = [];

    if (state.dirOrder === "tree") {
      // Preserve exact hierarchy order matching full.html
      const visitedOnce = new Set();
      function walk(id, depth, stack) {
        if (stack.has(id)) return;
        const t = TYPES[id];
        if (!t) return;
        const ok = !filtering || matched.has(id);
        if (ok) {
          rows.push({
            id,
            depth,
            dup: visitedOnce.has(id),
          });
          visitedOnce.add(id);
        }
        const nextStack = new Set(stack);
        nextStack.add(id);
        for (const ch of t.ch || []) {
          walk(ch, depth + 1, nextStack);
        }
      }
      for (const rootId of META.roots) {
        walk(rootId, 0, new Set());
      }
    } else {
      for (const id of ALL_TYPE_IDS) {
        if (!filtering || matched.has(id)) {
          rows.push({ id, depth: 0, dup: false });
        }
      }
    }

    const uniqueCount = new Set(rows.map((r) => r.id)).size;

    const listHtml =
      rows.length === 0
        ? '<div class="empty-state">当前筛选条件下无匹配条目。</div>'
        : rows
            .map((r, idx) => {
              const t = TYPES[r.id];
              const deferClass = idx >= 20 ? " is-deferred" : "";
              const indentPx = state.dirOrder === "tree" ? Math.min(r.depth, 7) * 14 : 0;
              const firstPath = getAncestorPaths(r.id)[0].join(" / ");
              const propInfo =
                t.k === "c" || t.k === "e"
                  ? `${(t.op || []).length} 专属 · ${(t.ch || []).length} 子项`
                  : KIND_LABELS[t.k];
              return (
                `<a href="#${r.id}" class="dir-row${deferClass}" data-open-detail="${r.id}">` +
                `<div class="dir-name-col" style="padding-inline-start:${indentPx}px">` +
                `<span class="dir-code">${escapeHtml(r.id)}${r.dup ? " *" : ""}</span>` +
                `<span class="dir-zh">${escapeHtml(t.zh)}</span>` +
                `</div>` +
                `<div class="dir-desc-col">` +
                `<span class="dir-desc">${escapeHtml(stripSchemaMarkup(t.dz) || t.zhDesc)}</span>` +
                `<span class="dir-path">${escapeHtml(firstPath)}</span>` +
                `</div>` +
                `<div class="dir-meta-col">${propInfo}</div>` +
                `</a>`
              );
            })
            .join("");

    el.directoryView.innerHTML = `
      <header class="directory-header">
        <h1 class="directory-h1">Schema.org 全量类型说明索引</h1>
        <p class="section-lead">完整收录 schema.org/docs/full.html 全部 ${META.totalTypes.toLocaleString()} 个条目，补充中文名称、定位说明与继承路径。点击任意一行可进入详情与 JSON-LD 代码生成器（带 * 表示该类型因多继承在树中再次出现）。</p>
        <div class="directory-controls">
          <div class="segmented" role="radiogroup" aria-label="全量索引排序方式">
            <label class="segmented-item">
              <input type="radio" name="dir-order" value="tree"${state.dirOrder === "tree" ? " checked" : ""}>
              <span>按层级树排列（对应 full.html）</span>
            </label>
            <label class="segmented-item">
              <input type="radio" name="dir-order" value="alpha"${state.dirOrder === "alpha" ? " checked" : ""}>
              <span>按字母 A-Z 排列</span>
            </label>
          </div>
          <span class="directory-stats">当前显示 ${uniqueCount.toLocaleString()} 个独立类型（共 ${rows.length.toLocaleString()} 行）</span>
        </div>
      </header>
      <div class="directory-list" id="directory-list">${listHtml}</div>
    `;

    el.directoryView.querySelectorAll('input[name="dir-order"]').forEach((radio) => {
      radio.addEventListener("change", (e) => {
        state.dirOrder = e.target.value;
        renderDirectoryView();
      });
    });
  }

  /* =========================================================
     Global Search Dropdown
     ========================================================= */
  function renderSearchDropdown() {
    const q = state.searchQuery.trim().toLowerCase();
    if (!q) {
      el.searchDropdown.hidden = true;
      el.searchDropdown.innerHTML = "";
      state.dropdownActiveIdx = -1;
      return;
    }

    const scored = [];
    for (const item of SEARCH_INDEX) {
      let score = 0;
      if (item.idLow === q) score = 1000;
      else if (item.idLow.startsWith(q)) score = 600 - item.id.length;
      else if (item.zhLow === q) score = 550;
      else if (item.zhLow.includes(q)) score = 350;
      else if (item.idLow.includes(q)) score = 300;
      else if (item.ownPropsLow.includes(q)) score = 180;
      else if (item.descLow.includes(q)) score = 100;
      if (score > 0) scored.push({ id: item.id, score });
    }
    scored.sort((a, b) => b.score - a.score || a.id.localeCompare(b.id));
    const top = scored.slice(0, 14);

    if (top.length === 0) {
      el.searchDropdown.innerHTML = `<div class="search-dropdown-meta">未找到与“${escapeHtml(state.searchQuery)}”匹配的类型或属性</div>`;
      el.searchDropdown.hidden = false;
      state.dropdownActiveIdx = -1;
      return;
    }

    state.dropdownActiveIdx = 0;
    const html =
      `<div class="search-dropdown-meta">找到 ${scored.length} 个匹配结果（显示前 ${top.length} 项，Enter 快速跳转）</div>` +
      top
        .map((hit, idx) => {
          const t = TYPES[hit.id];
          return (
            `<button type="button" class="search-item" role="option" aria-selected="${idx === 0}" data-jump-type="${hit.id}">` +
            `<span class="search-item-title"><span class="search-item-code">${escapeHtml(hit.id)}</span>` +
            `<span class="search-item-zh">${escapeHtml(t.zh)}</span></span>` +
            `<span class="search-item-kind">${KIND_LABELS[t.k]}</span>` +
            `<span class="search-item-desc">${escapeHtml(stripSchemaMarkup(t.dz) || t.zhDesc)}</span>` +
            `</button>`
          );
        })
        .join("");

    el.searchDropdown.innerHTML = html;
    el.searchDropdown.hidden = false;
  }

  /* =========================================================
     Navigation, Mode Switching, Drawer, Toast, Theme
     ========================================================= */
  function expandAncestorsOf(typeId) {
    const paths = getAncestorPaths(typeId);
    if (paths[0]) {
      for (let i = 0; i < paths[0].length - 1; i++) {
        state.expandedNodes.add(paths[0][i]);
      }
    }
  }

  function selectType(typeId, opts = {}) {
    if (!TYPES[typeId]) return;
    state.currentType = typeId;
    if (opts.switchToDetail !== false && state.mode !== "detail") {
      setMode("detail");
    }
    expandAncestorsOf(typeId);
    if (opts.updateHash !== false && window.location.hash !== `#${typeId}`) {
      window.history.pushState(null, "", `#${typeId}`);
    }
    document.title = `${typeId}（${TYPES[typeId].zh}）· Schema.org 全量类型百科`;
    renderDetailView(typeId);
    renderTree();
    if (opts.scrollTop !== false) {
      el.mainPane.scrollTop = 0;
    }
    if (opts.locateInTree) {
      scrollCurrentTreeNodeIntoView();
    }
    closeMobileDrawer();
  }

  function scrollCurrentTreeNodeIntoView() {
    const node = el.treeContainer.querySelector(`[data-node-id="${CSS.escape(state.currentType)}"]`);
    if (node) {
      node.scrollIntoView({ block: "center", behavior: "smooth" });
    }
  }

  function setMode(mode) {
    state.mode = mode;
    document.querySelectorAll('input[name="app-mode"]').forEach((r) => {
      r.checked = r.value === mode;
    });
    if (mode === "detail") {
      el.detailView.hidden = false;
      el.directoryView.hidden = true;
    } else {
      el.detailView.hidden = true;
      el.directoryView.hidden = false;
      renderDirectoryView();
    }
    el.mainPane.scrollTop = 0;
  }

  function openMobileDrawer() {
    el.sidebar.classList.add("is-open");
    el.drawerBackdrop.hidden = false;
    el.mobileMenuBtn.setAttribute("aria-expanded", "true");
  }

  function closeMobileDrawer() {
    el.sidebar.classList.remove("is-open");
    el.drawerBackdrop.hidden = true;
    el.mobileMenuBtn.setAttribute("aria-expanded", "false");
  }

  let toastTimer = null;
  function showToast(msg) {
    el.toast.textContent = msg;
    el.toast.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => {
      el.toast.hidden = true;
    }, 2200);
  }

  function initTheme() {
    const saved = localStorage.getItem("schema-explorer-theme");
    if (saved === "dark" || (!saved && window.matchMedia("(prefers-color-scheme: dark)").matches)) {
      document.documentElement.setAttribute("data-theme", "dark");
    }
    el.themeToggle.addEventListener("click", () => {
      const isDark = document.documentElement.getAttribute("data-theme") === "dark";
      if (isDark) {
        document.documentElement.removeAttribute("data-theme");
        localStorage.setItem("schema-explorer-theme", "light");
      } else {
        document.documentElement.setAttribute("data-theme", "dark");
        localStorage.setItem("schema-explorer-theme", "dark");
      }
    });
  }

  /* =========================================================
     Global Event Wiring
     ========================================================= */
  function bindGlobalEvents() {
    // Sidebar tree delegation
    el.treeContainer.addEventListener("click", (e) => {
      const toggleBtn = e.target.closest("[data-toggle-node]");
      if (toggleBtn) {
        e.preventDefault();
        const id = toggleBtn.dataset.toggleNode;
        if (state.expandedNodes.has(id)) state.expandedNodes.delete(id);
        else state.expandedNodes.add(id);
        renderTree();
        return;
      }
      const link = e.target.closest("[data-select-node]");
      if (link) {
        e.preventDefault();
        selectType(link.dataset.selectNode);
      }
    });

    // Main pane internal type links delegation
    el.mainPane.addEventListener("click", (e) => {
      const openDetail = e.target.closest("[data-open-detail]");
      if (openDetail) {
        e.preventDefault();
        selectType(openDetail.dataset.openDetail, { switchToDetail: true, locateInTree: true });
        return;
      }
      const typeLink = e.target.closest("[data-type-link]");
      if (typeLink) {
        e.preventDefault();
        selectType(typeLink.dataset.typeLink, { locateInTree: true });
      }
    });

    // Brand link
    document.getElementById("brand-home").addEventListener("click", (e) => {
      e.preventDefault();
      selectType("Thing", { switchToDetail: true });
    });

    // Mode segmented control
    document.querySelectorAll('input[name="app-mode"]').forEach((radio) => {
      radio.addEventListener("change", (e) => {
        setMode(e.target.value);
      });
    });

    // Filters
    const onFilterChange = () => {
      state.filterKind = el.filterKind.value;
      state.filterBranch = el.filterBranch.value;
      state.filterPart = el.filterPart.value;
      renderTree();
      if (state.mode === "directory") renderDirectoryView();
    };
    el.filterKind.addEventListener("change", onFilterChange);
    el.filterBranch.addEventListener("change", onFilterChange);
    el.filterPart.addEventListener("change", onFilterChange);

    // Tree toolbar actions
    el.btnExpandAll.addEventListener("click", () => {
      for (const id of ALL_TYPE_IDS) {
        if (TYPES[id].ch && TYPES[id].ch.length > 0) {
          state.expandedNodes.add(id);
        }
      }
      renderTree();
    });

    el.btnCollapseAll.addEventListener("click", () => {
      state.expandedNodes = new Set(["Thing", "DataType"]);
      renderTree();
    });

    el.btnLocateCurrent.addEventListener("click", () => {
      expandAncestorsOf(state.currentType);
      renderTree();
      scrollCurrentTreeNodeIntoView();
    });

    // Search input + keyboard navigation
    el.searchInput.addEventListener("input", (e) => {
      state.searchQuery = e.target.value;
      renderSearchDropdown();
      renderTree();
      if (state.mode === "directory") renderDirectoryView();
    });

    el.searchInput.addEventListener("focus", () => {
      if (state.searchQuery.trim()) renderSearchDropdown();
    });

    el.searchInput.addEventListener("keydown", (e) => {
      const items = Array.from(el.searchDropdown.querySelectorAll("[data-jump-type]"));
      if (e.key === "ArrowDown" && items.length > 0) {
        e.preventDefault();
        state.dropdownActiveIdx = (state.dropdownActiveIdx + 1) % items.length;
        items.forEach((it, i) => it.setAttribute("aria-selected", String(i === state.dropdownActiveIdx)));
        items[state.dropdownActiveIdx].scrollIntoView({ block: "nearest" });
      } else if (e.key === "ArrowUp" && items.length > 0) {
        e.preventDefault();
        state.dropdownActiveIdx = (state.dropdownActiveIdx - 1 + items.length) % items.length;
        items.forEach((it, i) => it.setAttribute("aria-selected", String(i === state.dropdownActiveIdx)));
        items[state.dropdownActiveIdx].scrollIntoView({ block: "nearest" });
      } else if (e.key === "Enter" && items.length > 0) {
        e.preventDefault();
        const chosen = items[Math.max(0, state.dropdownActiveIdx)];
        if (chosen) {
          el.searchDropdown.hidden = true;
          selectType(chosen.dataset.jumpType, { locateInTree: true });
        }
      } else if (e.key === "Escape") {
        el.searchDropdown.hidden = true;
        el.searchInput.blur();
      }
    });

    el.searchDropdown.addEventListener("click", (e) => {
      const btn = e.target.closest("[data-jump-type]");
      if (btn) {
        el.searchDropdown.hidden = true;
        selectType(btn.dataset.jumpType, { locateInTree: true });
      }
    });

    document.addEventListener("click", (e) => {
      if (!e.target.closest(".topbar-search")) {
        el.searchDropdown.hidden = true;
      }
    });

    // Global '/' shortcut to focus search
    document.addEventListener("keydown", (e) => {
      if (
        e.key === "/" &&
        !e.ctrlKey &&
        !e.metaKey &&
        !e.altKey &&
        document.activeElement.tagName !== "INPUT" &&
        document.activeElement.tagName !== "TEXTAREA" &&
        document.activeElement.tagName !== "SELECT"
      ) {
        e.preventDefault();
        el.searchInput.focus();
        el.searchInput.select();
      } else if (e.key === "Escape") {
        closeMobileDrawer();
      }
    });

    // Mobile drawer
    el.mobileMenuBtn.addEventListener("click", () => {
      if (el.sidebar.classList.contains("is-open")) closeMobileDrawer();
      else openMobileDrawer();
    });
    el.drawerBackdrop.addEventListener("click", closeMobileDrawer);

    // Hash routing (Back/Forward browser buttons)
    window.addEventListener("hashchange", () => {
      const target = decodeURIComponent(window.location.hash.replace(/^#/, ""));
      if (target && TYPES[target] && target !== state.currentType) {
        selectType(target, { updateHash: false, locateInTree: true });
      }
    });
  }

  /* =========================================================
     Bootstrap
     ========================================================= */
  initTheme();
  bindGlobalEvents();

  const params = new URLSearchParams(window.location.search);
  const initialTab = params.get("tab");
  if (initialTab === "usage" || initialTab === "properties" || initialTab === "relations") {
    state.activeTab = initialTab;
  }
  const initialHash = decodeURIComponent(window.location.hash.replace(/^#/, ""));
  const initialType = initialHash && TYPES[initialHash] ? initialHash : "Thing";
  selectType(initialType, { updateHash: false, scrollTop: false });
  if (params.get("mode") === "directory") {
    setMode("directory");
  }
})();
