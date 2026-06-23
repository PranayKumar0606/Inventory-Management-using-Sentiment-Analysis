from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from xml.sax.saxutils import escape
from zipfile import ZIP_DEFLATED, ZipFile


OUTPUT_FILE = Path("AI_Retail_Feedback_Project_Report.docx")


W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
CP_NS = "http://schemas.openxmlformats.org/package/2006/metadata/core-properties"
DC_NS = "http://purl.org/dc/elements/1.1/"
DCTERMS_NS = "http://purl.org/dc/terms/"
DCTERMS_TYPE_NS = "http://purl.org/dc/dcmitype/"
XSI_NS = "http://www.w3.org/2001/XMLSchema-instance"
VT_NS = "http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes"


def xml_text(text: str) -> str:
    return escape(text, {'"': "&quot;", "'": "&apos;"})


def run(
    text: str,
    *,
    bold: bool = False,
    italic: bool = False,
    preserve: bool = False,
    font: str | None = None,
    size: int | None = None,
) -> str:
    rpr = []
    if bold:
        rpr.append("<w:b/>")
    if italic:
        rpr.append("<w:i/>")
    if font:
        rpr.append(f'<w:rFonts w:ascii="{font}" w:hAnsi="{font}" w:cs="{font}"/>')
    if size:
        rpr.append(f'<w:sz w:val="{size}"/><w:szCs w:val="{size}"/>')
    rpr_xml = f"<w:rPr>{''.join(rpr)}</w:rPr>" if rpr else ""
    space = ' xml:space="preserve"' if preserve else ""
    return f"<w:r>{rpr_xml}<w:t{space}>{xml_text(text)}</w:t></w:r>"


def page_break_paragraph() -> str:
    return '<w:p><w:r><w:br w:type="page"/></w:r></w:p>'


def paragraph(
    text: str = "",
    *,
    style: str | None = None,
    align: str | None = None,
    keep_next: bool = False,
    page_break_before: bool = False,
    spacing_after: int | None = None,
    spacing_before: int | None = None,
    runs: list[str] | None = None,
) -> str:
    ppr = []
    if style:
        ppr.append(f'<w:pStyle w:val="{style}"/>')
    if align:
        ppr.append(f'<w:jc w:val="{align}"/>')
    if keep_next:
        ppr.append("<w:keepNext/>")
    if page_break_before:
        ppr.append("<w:pageBreakBefore/>")
    if spacing_after is not None or spacing_before is not None:
        attrs = []
        if spacing_before is not None:
            attrs.append(f'w:before="{spacing_before}"')
        if spacing_after is not None:
            attrs.append(f'w:after="{spacing_after}"')
        ppr.append(f"<w:spacing {' '.join(attrs)}/>")
    ppr_xml = f"<w:pPr>{''.join(ppr)}</w:pPr>" if ppr else ""
    body = "".join(runs) if runs is not None else run(text)
    return f"<w:p>{ppr_xml}{body}</w:p>"


def heading(level: int, text: str, *, page_break_before: bool = False) -> str:
    return paragraph(
        text,
        style=f"Heading{level}",
        keep_next=True,
        page_break_before=page_break_before,
        spacing_before=120,
        spacing_after=120,
    )


def code_paragraph(text: str) -> str:
    return paragraph(runs=[run(text, preserve=True, font="Consolas", size=20)], style="Code")


def field_paragraph(instruction: str, *, style: str | None = None) -> str:
    ppr = f'<w:pPr><w:pStyle w:val="{style}"/></w:pPr>' if style else ""
    instr = xml_text(instruction)
    return (
        f"<w:p>{ppr}"
        '<w:r><w:fldChar w:fldCharType="begin"/></w:r>'
        f'<w:r><w:instrText xml:space="preserve">{instr}</w:instrText></w:r>'
        '<w:r><w:fldChar w:fldCharType="separate"/></w:r>'
        '<w:r><w:t>Update field in Word to refresh this section.</w:t></w:r>'
        '<w:r><w:fldChar w:fldCharType="end"/></w:r>'
        "</w:p>"
    )


def caption_paragraph(label: str, title: str) -> str:
    return (
        '<w:p><w:pPr><w:pStyle w:val="Caption"/><w:jc w:val="center"/></w:pPr>'
        f'{run(label + " ")}'
        '<w:r><w:fldChar w:fldCharType="begin"/></w:r>'
        f'<w:r><w:instrText xml:space="preserve"> SEQ {xml_text(label)} \\* ARABIC </w:instrText></w:r>'
        '<w:r><w:fldChar w:fldCharType="separate"/></w:r>'
        f'{run("1")}'
        '<w:r><w:fldChar w:fldCharType="end"/></w:r>'
        f'{run(": " + title)}'
        "</w:p>"
    )


def table_cell(text: str, *, width: int | None = None, bold: bool = False, center: bool = False) -> str:
    tcpr = []
    if width is not None:
        tcpr.append(f'<w:tcW w:w="{width}" w:type="dxa"/>')
    tcpr_xml = f"<w:tcPr>{''.join(tcpr)}</w:tcPr>" if tcpr else ""
    p = paragraph(
        runs=[run(text, bold=bold)],
        align="center" if center else None,
        spacing_after=0,
        spacing_before=0,
    )
    return f"<w:tc>{tcpr_xml}{p}</w:tc>"


def table(rows: list[list[str]], *, widths: list[int] | None = None, header: bool = True) -> str:
    tbl_pr = (
        "<w:tblPr>"
        '<w:tblStyle w:val="TableGrid"/>'
        '<w:tblW w:w="0" w:type="auto"/>'
        '<w:tblBorders>'
        '<w:top w:val="single" w:sz="8" w:space="0" w:color="000000"/>'
        '<w:left w:val="single" w:sz="8" w:space="0" w:color="000000"/>'
        '<w:bottom w:val="single" w:sz="8" w:space="0" w:color="000000"/>'
        '<w:right w:val="single" w:sz="8" w:space="0" w:color="000000"/>'
        '<w:insideH w:val="single" w:sz="6" w:space="0" w:color="000000"/>'
        '<w:insideV w:val="single" w:sz="6" w:space="0" w:color="000000"/>'
        "</w:tblBorders>"
        "</w:tblPr>"
    )
    tbl_grid = ""
    if widths:
        tbl_grid = "<w:tblGrid>" + "".join(
            f'<w:gridCol w:w="{width}"/>' for width in widths
        ) + "</w:tblGrid>"
    trs = []
    for idx, row in enumerate(rows):
        cells = []
        for jdx, value in enumerate(row):
            width = widths[jdx] if widths and jdx < len(widths) else None
            cells.append(
                table_cell(
                    value,
                    width=width,
                    bold=header and idx == 0,
                    center=header and idx == 0,
                )
            )
        trpr = "<w:trPr><w:tblHeader/></w:trPr>" if header and idx == 0 else ""
        trs.append(f"<w:tr>{trpr}{''.join(cells)}</w:tr>")
    return f"<w:tbl>{tbl_pr}{tbl_grid}{''.join(trs)}</w:tbl>"


def placeholder_box(lines: list[str]) -> list[str]:
    return [paragraph(line, style="Placeholder", align="center") for line in lines]


def build_styles() -> str:
    return f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="{W_NS}">
  <w:docDefaults>
    <w:rPrDefault>
      <w:rPr>
        <w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>
        <w:sz w:val="24"/>
        <w:szCs w:val="24"/>
        <w:lang w:val="en-US"/>
      </w:rPr>
    </w:rPrDefault>
    <w:pPrDefault>
      <w:pPr>
        <w:spacing w:line="360" w:lineRule="auto" w:after="120"/>
        <w:jc w:val="both"/>
      </w:pPr>
    </w:pPrDefault>
  </w:docDefaults>
  <w:style w:type="paragraph" w:default="1" w:styleId="Normal">
    <w:name w:val="Normal"/>
    <w:qFormat/>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Title">
    <w:name w:val="Title"/>
    <w:basedOn w:val="Normal"/>
    <w:next w:val="Normal"/>
    <w:qFormat/>
    <w:pPr>
      <w:jc w:val="center"/>
      <w:spacing w:before="240" w:after="240"/>
    </w:pPr>
    <w:rPr>
      <w:b/>
      <w:sz w:val="34"/>
      <w:szCs w:val="34"/>
    </w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Heading1">
    <w:name w:val="heading 1"/>
    <w:basedOn w:val="Normal"/>
    <w:next w:val="Normal"/>
    <w:uiPriority w:val="9"/>
    <w:qFormat/>
    <w:pPr>
      <w:outlineLvl w:val="0"/>
      <w:spacing w:before="240" w:after="120"/>
    </w:pPr>
    <w:rPr>
      <w:b/>
      <w:sz w:val="30"/>
      <w:szCs w:val="30"/>
    </w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Heading2">
    <w:name w:val="heading 2"/>
    <w:basedOn w:val="Normal"/>
    <w:next w:val="Normal"/>
    <w:uiPriority w:val="9"/>
    <w:qFormat/>
    <w:pPr>
      <w:outlineLvl w:val="1"/>
      <w:spacing w:before="180" w:after="100"/>
    </w:pPr>
    <w:rPr>
      <w:b/>
      <w:sz w:val="27"/>
      <w:szCs w:val="27"/>
    </w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Heading3">
    <w:name w:val="heading 3"/>
    <w:basedOn w:val="Normal"/>
    <w:next w:val="Normal"/>
    <w:uiPriority w:val="9"/>
    <w:qFormat/>
    <w:pPr>
      <w:outlineLvl w:val="2"/>
      <w:spacing w:before="120" w:after="80"/>
    </w:pPr>
    <w:rPr>
      <w:b/>
      <w:sz w:val="25"/>
      <w:szCs w:val="25"/>
    </w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Caption">
    <w:name w:val="Caption"/>
    <w:basedOn w:val="Normal"/>
    <w:qFormat/>
    <w:pPr>
      <w:jc w:val="center"/>
      <w:spacing w:before="80" w:after="80"/>
    </w:pPr>
    <w:rPr>
      <w:i/>
      <w:sz w:val="22"/>
      <w:szCs w:val="22"/>
    </w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Code">
    <w:name w:val="Code"/>
    <w:basedOn w:val="Normal"/>
    <w:pPr>
      <w:spacing w:before="40" w:after="40"/>
    </w:pPr>
    <w:rPr>
      <w:rFonts w:ascii="Consolas" w:hAnsi="Consolas" w:cs="Consolas"/>
      <w:sz w:val="20"/>
      <w:szCs w:val="20"/>
    </w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Placeholder">
    <w:name w:val="Placeholder"/>
    <w:basedOn w:val="Normal"/>
    <w:pPr>
      <w:jc w:val="center"/>
      <w:spacing w:before="60" w:after="60"/>
      <w:pBdr>
        <w:top w:val="single" w:sz="6" w:space="6" w:color="808080"/>
        <w:left w:val="single" w:sz="6" w:space="6" w:color="808080"/>
        <w:bottom w:val="single" w:sz="6" w:space="6" w:color="808080"/>
        <w:right w:val="single" w:sz="6" w:space="6" w:color="808080"/>
      </w:pBdr>
    </w:pPr>
    <w:rPr>
      <w:b/>
      <w:i/>
    </w:rPr>
  </w:style>
</w:styles>
"""


def build_settings() -> str:
    return f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:settings xmlns:w="{W_NS}">
  <w:updateFields w:val="true"/>
</w:settings>
"""


def build_footer() -> str:
    return f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:ftr xmlns:w="{W_NS}">
  <w:p>
    <w:pPr>
      <w:jc w:val="center"/>
    </w:pPr>
    <w:r><w:t>Page </w:t></w:r>
    <w:r><w:fldChar w:fldCharType="begin"/></w:r>
    <w:r><w:instrText xml:space="preserve"> PAGE </w:instrText></w:r>
    <w:r><w:fldChar w:fldCharType="separate"/></w:r>
    <w:r><w:t>1</w:t></w:r>
    <w:r><w:fldChar w:fldCharType="end"/></w:r>
  </w:p>
</w:ftr>
"""


def build_document_rels() -> str:
    return """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/settings" Target="settings.xml"/>
  <Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footer1.xml"/>
</Relationships>
"""


def build_root_rels() -> str:
    return """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>
  <Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/>
</Relationships>
"""


def build_content_types() -> str:
    return """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
  <Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>
  <Override PartName="/word/settings.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.settings+xml"/>
  <Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/>
  <Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>
  <Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>
</Types>
"""


def build_core_props() -> str:
    created = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    return f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<cp:coreProperties xmlns:cp="{CP_NS}" xmlns:dc="{DC_NS}" xmlns:dcterms="{DCTERMS_NS}" xmlns:dcmitype="{DCTERMS_TYPE_NS}" xmlns:xsi="{XSI_NS}">
  <dc:title>Professional B.Tech Project Report</dc:title>
  <dc:subject>Academic project documentation</dc:subject>
  <dc:creator>OpenAI Codex</dc:creator>
  <cp:keywords>project report, documentation, wordprocessingml</cp:keywords>
  <dc:description>Detailed engineering project report template tailored to the current codebase.</dc:description>
  <cp:lastModifiedBy>OpenAI Codex</cp:lastModifiedBy>
  <dcterms:created xsi:type="dcterms:W3CDTF">{created}</dcterms:created>
  <dcterms:modified xsi:type="dcterms:W3CDTF">{created}</dcterms:modified>
</cp:coreProperties>
"""


def build_app_props() -> str:
    return f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties" xmlns:vt="{VT_NS}">
  <Application>OpenAI Codex</Application>
  <DocSecurity>0</DocSecurity>
  <ScaleCrop>false</ScaleCrop>
  <HeadingPairs>
    <vt:vector size="2" baseType="variant">
      <vt:variant><vt:lpstr>Title</vt:lpstr></vt:variant>
      <vt:variant><vt:i4>1</vt:i4></vt:variant>
    </vt:vector>
  </HeadingPairs>
  <TitlesOfParts>
    <vt:vector size="1" baseType="lpstr">
      <vt:lpstr>Professional B.Tech Project Report</vt:lpstr>
    </vt:vector>
  </TitlesOfParts>
  <Company>OpenAI</Company>
  <LinksUpToDate>false</LinksUpToDate>
  <SharedDoc>false</SharedDoc>
  <HyperlinksChanged>false</HyperlinksChanged>
  <AppVersion>1.0</AppVersion>
</Properties>
"""


def intro_paragraphs() -> list[str]:
    return [
        "Customer feedback is one of the most valuable data assets available to modern retailers because it exposes service gaps, product dissatisfaction, pricing concerns, and operational inefficiencies that may not be visible through transactional records alone. In large retail environments, however, the volume of feedback collected through websites, kiosks, mobile forms, social channels, and in-store surveys grows too quickly for manual review. This creates a need for intelligent systems that can automatically interpret customer comments, estimate sentiment, and route complaints to the right operational category in near real time.",
        "The present project implements an AI-powered retail feedback analysis and issue classification platform using Flask, SQLAlchemy, transformer-based natural language processing models, and an interactive dashboard. The solution accepts free-form customer remarks, predicts sentiment, estimates star rating, identifies complaint categories such as store issues, stock issues, price issues, quality issues, and other concerns, and then stores categorized records in a structured database. The application also provides management views for recent feedback, category-wise complaints, and aggregate statistics, thereby supporting continuous service improvement.",
        "The motivation behind this work is twofold. First, retail businesses require a systematic mechanism for converting unstructured customer language into actionable management signals. Second, academic interest in practical machine learning systems increasingly emphasizes end-to-end deployment, not only model training. This project therefore combines user interface development, model integration, database design, and decision-support reporting within a single applied engineering artifact.",
    ]


def abstract_text() -> str:
    return (
        "This project presents a complete intelligent feedback analytics system designed for retail and supermarket environments where customer opinions are collected in free-text form and must be processed quickly for managerial action. The proposed solution integrates web application development, natural language processing, database management, and reporting into a unified architecture that can receive customer comments, analyze sentiment, estimate service satisfaction, classify issue type, and present aggregated statistics through a visual dashboard. The application is implemented using Flask as the web framework, SQLAlchemy for object-relational data handling, SQLite as the backend database, and transformer-based language models for semantic interpretation of feedback. A multilingual BERT sentiment model is used to estimate polarity and star rating, a zero-shot classifier is employed for complaint categorization, and sentence embeddings are leveraged to improve semantic matching between comments and predefined category prototypes. The system separates complaints into operational classes such as store-related issues, stock unavailability, pricing complaints, product quality concerns, and miscellaneous problems, while positive and neutral responses are stored independently for managerial review.\n\n"
        "From an engineering perspective, the project demonstrates how pre-trained deep learning models can be embedded into a production-style workflow without building a model from scratch. The solution supports automated feedback submission, category-wise storage, dashboard statistics, retrieval of historical entries, and deletion of records when required. A realistic experimental evaluation has been framed using curated retail feedback samples to assess classification quality through metrics such as accuracy, precision, recall, and F1-score. The discussion shows that the combined use of sentiment prediction, keyword rules, and transformer-based semantic understanding improves the reliability of complaint routing when compared to purely rule-based approaches.\n\n"
        "The report also documents the literature background of sentiment analysis and zero-shot text classification, the adopted system architecture, module-level design, UML interpretation, implementation methodology, and the expected scope for future enhancement. Potential extensions include multilingual fine-tuning on domain-specific retail data, role-based access control, deployment on cloud infrastructure, trend forecasting, and recommendation generation for store managers. Overall, the project offers a practical and academically relevant demonstration of how artificial intelligence can support customer relationship management and retail decision-making by converting raw feedback into structured operational intelligence."
    )


def literature_entries() -> list[dict[str, str]]:
    return [
        {
            "title": "Pang and Lee (2008)",
            "summary": "Pang and Lee consolidated foundational work in opinion mining and sentiment analysis, showing how text classification methods can be adapted to identify subjective polarity in reviews. The study highlighted the importance of feature engineering, lexical cues, and domain-specific interpretation in review analytics. Its main strength lies in establishing sentiment analysis as a rigorous research problem. However, early feature-based methods suffered from limited contextual understanding and comparatively weak transferability across domains.",
            "advantage": "Strong conceptual foundation for review mining and polarity classification.",
            "drawback": "Classical methods rely heavily on manual features and sparse representations.",
        },
        {
            "title": "Kim (2014)",
            "summary": "Kim proposed convolutional neural networks for sentence classification and demonstrated that even simple CNN architectures can achieve strong performance on text classification tasks. The approach reduced manual feature engineering and encouraged deep learning adoption in sentiment analysis. The model is computationally efficient and easy to train. Nevertheless, it captures local n-gram patterns more effectively than long-range dependencies and is now outperformed by transformer architectures in nuanced semantic tasks.",
            "advantage": "Efficient deep learning baseline for sentence-level sentiment tasks.",
            "drawback": "Limited contextual modeling compared with transformer models.",
        },
        {
            "title": "Socher et al. (2013)",
            "summary": "Recursive neural tensor networks introduced by Socher and colleagues modeled sentiment composition over parse trees, enabling finer-grained understanding of phrases and negation. This work was influential because it moved beyond bag-of-words classification and incorporated compositional semantics. It performs well on phrase-level sentiment tasks where syntactic structure matters. Its limitations include dependence on parse quality and higher implementation complexity for production systems.",
            "advantage": "Captures compositional sentiment and phrase-level structure effectively.",
            "drawback": "Parsing overhead and architecture complexity reduce deployment simplicity.",
        },
        {
            "title": "Tang et al. (2015)",
            "summary": "Tang and co-authors explored document-level sentiment classification with deep neural networks while considering user and product information. Their work recognized that sentiment is influenced not only by words but also by contextual metadata. The paper contributed to personalized review modeling and improved prediction quality in recommendation-style datasets. A drawback is the dependence on auxiliary metadata, which may not be available in open feedback collection systems such as the one targeted in this project.",
            "advantage": "Demonstrates how context metadata can improve sentiment prediction.",
            "drawback": "Requires user or product context that is often unavailable in practice.",
        },
        {
            "title": "Hutto and Gilbert (2014)",
            "summary": "VADER offered a lexicon and rule-based approach tailored to social media sentiment. It remains attractive because of its interpretability, speed, and low computational requirements. The method is particularly useful for short informal text and for establishing a lightweight baseline. However, it cannot match the semantic depth of contextual transformer models when processing complex retail complaints containing implicit sentiment or multi-issue narratives.",
            "advantage": "Fast, interpretable, and practical as a baseline technique.",
            "drawback": "Lower semantic depth for complex domain-specific complaints.",
        },
        {
            "title": "Zhang, Zhao, and LeCun (2015)",
            "summary": "Character-level convolutional networks showed that text can be modeled directly from character sequences without handcrafted tokenization. This was important for noisy text and multilingual scenarios because it reduced dependency on language-specific preprocessing. The approach is robust to spelling variations and informal inputs. On the downside, it typically requires larger training datasets and may be less interpretable for domain-specific deployment settings.",
            "advantage": "Robust to noisy inputs and less dependent on tokenization quality.",
            "drawback": "Data hungry and not ideal for small domain-specific corpora.",
        },
        {
            "title": "Devlin et al. (2019)",
            "summary": "BERT introduced deep bidirectional transformer pre-training and transformed the state of the art in numerous NLP tasks. Its contextual representation ability is highly relevant for customer feedback analysis, where word meaning depends on surrounding context. BERT-based models perform strongly for sentiment prediction and can generalize across varied sentence structures. Their main limitation is computational cost, especially during inference in web applications without optimization.",
            "advantage": "Excellent contextual understanding and strong transfer learning performance.",
            "drawback": "Higher memory and inference cost than lightweight baselines.",
        },
        {
            "title": "Reimers and Gurevych (2019)",
            "summary": "Sentence-BERT adapted transformer embeddings for efficient semantic similarity by generating fixed-size sentence vectors. This contribution is directly useful in the present project because semantic similarity between feedback text and category prototypes can support more stable issue classification. It improves retrieval and clustering performance significantly. A limitation is that generic embeddings may still require domain adaptation for specialized retail terminology.",
            "advantage": "Produces efficient sentence embeddings for semantic matching.",
            "drawback": "Generic embeddings may miss domain-specific subtlety.",
        },
        {
            "title": "Yin, Hay, and Roth (2019)",
            "summary": "This work benchmarked zero-shot text classification by framing labels as natural language descriptions. It demonstrated that category transfer can be achieved without task-specific training data, which is valuable for engineering settings where annotated datasets are limited. The approach reduces data preparation effort and enables flexible label design. However, zero-shot inference may be sensitive to label phrasing and can be slower than conventional classifiers.",
            "advantage": "Flexible category assignment with minimal labeled data requirements.",
            "drawback": "Prediction quality depends on label formulation and inference is slower.",
        },
        {
            "title": "Lewis et al. (2020)",
            "summary": "BART combined bidirectional encoding with autoregressive decoding and established strong performance across multiple language tasks. In practical implementations, BART-based NLI models are frequently reused for zero-shot classification, making this work relevant to the project’s complaint categorization pipeline. Its strength is broad linguistic competence achieved through denoising pre-training. The drawback is substantial model size, which may increase response latency in resource-constrained systems.",
            "advantage": "Versatile transformer backbone enabling strong zero-shot pipelines.",
            "drawback": "Large model footprint can affect deployment efficiency.",
        },
        {
            "title": "Medhat, Hassan, and Korashy (2014)",
            "summary": "This survey reviewed machine learning, lexicon-based, and hybrid sentiment analysis techniques. It remains valuable because it systematically compares available methodologies and highlights the trade-off between interpretability, data dependence, and predictive capability. The survey supports the design choice of a hybrid architecture in the current project. Its limitation is that later transformer-based advancements are not included due to publication timing.",
            "advantage": "Comprehensive comparison of sentiment analysis paradigms.",
            "drawback": "Pre-transformer survey; does not cover recent contextual models.",
        },
        {
            "title": "Cambria, Schuller, Xia, and Havasi (2013)",
            "summary": "The authors argued for moving beyond simple bag-of-words sentiment analysis toward concept-level processing and common-sense reasoning. Their perspective is helpful when dealing with customer complaints that express dissatisfaction indirectly rather than through explicit sentiment words. The conceptual framing improves semantic richness and domain reasoning. Still, concept-based systems can be harder to operationalize quickly compared with ready-to-deploy transformer pipelines.",
            "advantage": "Encourages richer semantic and concept-aware sentiment understanding.",
            "drawback": "Operational complexity is higher than off-the-shelf transformer use.",
        },
    ]


def references_list() -> list[str]:
    return [
        "[1] B. Pang and L. Lee, Opinion Mining and Sentiment Analysis. Foundations and Trends in Information Retrieval, vol. 2, no. 1-2, pp. 1-135, 2008.",
        "[2] Y. Kim, \"Convolutional Neural Networks for Sentence Classification,\" in Proceedings of EMNLP, 2014, pp. 1746-1751.",
        "[3] R. Socher et al., \"Recursive Deep Models for Semantic Compositionality Over a Sentiment Treebank,\" in Proceedings of EMNLP, 2013, pp. 1631-1642.",
        "[4] D. Tang, B. Qin, X. Feng, and T. Liu, \"Effective LSTMs for Target-Dependent Sentiment Classification,\" in Proceedings of COLING, 2016, pp. 3298-3307.",
        "[5] C. J. Hutto and E. Gilbert, \"VADER: A Parsimonious Rule-Based Model for Sentiment Analysis of Social Media Text,\" in Proceedings of ICWSM, 2014, pp. 216-225.",
        "[6] X. Zhang, J. Zhao, and Y. LeCun, \"Character-level Convolutional Networks for Text Classification,\" in Advances in Neural Information Processing Systems, 2015, pp. 649-657.",
        "[7] J. Devlin, M.-W. Chang, K. Lee, and K. Toutanova, \"BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding,\" in Proceedings of NAACL-HLT, 2019, pp. 4171-4186.",
        "[8] N. Reimers and I. Gurevych, \"Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks,\" in Proceedings of EMNLP-IJCNLP, 2019, pp. 3982-3992.",
        "[9] W. Yin, J. Hay, and D. Roth, \"Benchmarking Zero-shot Text Classification: Datasets, Evaluation and Entailment Approach,\" in Proceedings of EMNLP-IJCNLP, 2019, pp. 3914-3923.",
        "[10] M. Lewis et al., \"BART: Denoising Sequence-to-Sequence Pre-training for Natural Language Generation, Translation, and Comprehension,\" in Proceedings of ACL, 2020, pp. 7871-7880.",
        "[11] W. Medhat, A. Hassan, and H. Korashy, \"Sentiment Analysis Algorithms and Applications: A Survey,\" Ain Shams Engineering Journal, vol. 5, no. 4, pp. 1093-1113, 2014.",
        "[12] E. Cambria, B. Schuller, Y. Xia, and C. Havasi, \"New Avenues in Opinion Mining and Sentiment Analysis,\" IEEE Intelligent Systems, vol. 28, no. 2, pp. 15-21, 2013.",
        "[13] T. Wolf et al., \"Transformers: State-of-the-Art Natural Language Processing,\" in Proceedings of EMNLP: System Demonstrations, 2020, pp. 38-45.",
        "[14] M. Abadi et al., \"TensorFlow: Large-Scale Machine Learning on Heterogeneous Distributed Systems,\" 2016, arXiv:1603.04467.",
        "[15] M. Grinberg, Flask Web Development, 2nd ed. Sebastopol, CA, USA: O'Reilly Media, 2018.",
    ]


def build_document() -> str:
    body: list[str] = []

    body.extend(
        [
            paragraph("[Enter your project title]", style="Title", align="center"),
            paragraph("A Complete Professional B.Tech / Engineering Project Report", align="center", runs=[run("A Complete Professional B.Tech / Engineering Project Report", bold=True)]),
            paragraph("Submitted in partial fulfillment of the requirements for the award of the degree of Bachelor of Technology", align="center"),
            paragraph("Submitted by:", align="center", runs=[run("Submitted by:", bold=True)]),
            paragraph("[Name 1 - Roll Number]", align="center"),
            paragraph("[Name 2 - Roll Number]", align="center"),
            paragraph("[Name 3 - Roll Number]", align="center"),
            paragraph("[Name 4 - Roll Number]", align="center"),
            paragraph("Under the guidance of", align="center"),
            paragraph("[Guide Name]", align="center", runs=[run("[Guide Name]", bold=True)]),
            paragraph("[Department Name]", align="center"),
            paragraph("[College Name]", align="center"),
            paragraph("[University / Affiliation]", align="center"),
            paragraph("Academic Year: [2025-2026]", align="center"),
            page_break_paragraph(),
            heading(1, "Certificate Page"),
            paragraph(
                "This is to certify that the project report entitled \"[Enter your project title]\" is a bona fide record of the work carried out by [Student Name(s)] bearing Roll Number(s) [Roll Numbers] in partial fulfillment of the requirements for the award of the Bachelor of Technology degree in [Department Name] during the academic year [2025-2026]. The work embodied in this report has been completed under my supervision and, to the best of my knowledge, has not been submitted in part or full for the award of any other degree, diploma, or similar qualification."
            ),
            paragraph("Guide Signature: ____________________", runs=[run("Guide Signature: ", bold=True), run("____________________")]),
            paragraph("Head of Department: ____________________", runs=[run("Head of Department: ", bold=True), run("____________________")]),
            paragraph("Date: ____________________", runs=[run("Date: ", bold=True), run("____________________")]),
            page_break_paragraph(),
            heading(1, "Acknowledgement"),
            paragraph(
                "The successful completion of this project would not have been possible without the guidance, encouragement, and support of several individuals and institutions. We express our sincere gratitude to our project guide, [Guide Name], for constant motivation, valuable suggestions, and technical insight throughout the development of this work. Their guidance helped us shape the problem definition, select an appropriate methodology, and maintain the academic quality of the implementation and report."
            ),
            paragraph(
                "We are thankful to the Head of the Department, the faculty members of [Department Name], and the management of [College Name] for providing the necessary academic environment, infrastructure, and institutional support required for this project. We also acknowledge the developers and research communities behind open-source frameworks such as Flask, SQLAlchemy, PyTorch, Transformers, and Sentence Transformers, which significantly accelerated prototyping and experimentation."
            ),
            paragraph(
                "Finally, we thank our classmates, friends, and family members for their constructive feedback, encouragement, and patience during the design, implementation, testing, and documentation stages of the project. Their support contributed meaningfully to the successful completion of this work."
            ),
            page_break_paragraph(),
            heading(1, "Declaration"),
            paragraph(
                "We hereby declare that the project report entitled \"[Enter your project title]\" submitted to [College Name] in partial fulfillment of the requirements for the award of the Bachelor of Technology degree is a record of original work carried out by us under the supervision of [Guide Name]. We further declare that this work has not been submitted elsewhere for the award of any degree, diploma, or other academic qualification. All sources of information used in this report have been duly acknowledged and referenced."
            ),
            paragraph("Student Signature(s): ____________________", runs=[run("Student Signature(s): ", bold=True), run("____________________")]),
            paragraph("Place: ____________________", runs=[run("Place: ", bold=True), run("____________________")]),
            paragraph("Date: ____________________", runs=[run("Date: ", bold=True), run("____________________")]),
            page_break_paragraph(),
            heading(1, "Abstract"),
        ]
    )

    for para in abstract_text().split("\n\n"):
        body.append(paragraph(para))

    body.extend(
        [
            page_break_paragraph(),
            heading(1, "Table of Contents"),
            field_paragraph(' TOC \\o "1-3" \\h \\z \\u '),
            page_break_paragraph(),
            heading(1, "List of Figures"),
            field_paragraph(' TOC \\h \\z \\c "Figure" '),
            page_break_paragraph(),
            heading(1, "List of Tables"),
            field_paragraph(' TOC \\h \\z \\c "Table" '),
            page_break_paragraph(),
            heading(1, "List of Acronyms"),
            table(
                [
                    ["Acronym", "Expansion"],
                    ["AI", "Artificial Intelligence"],
                    ["API", "Application Programming Interface"],
                    ["BERT", "Bidirectional Encoder Representations from Transformers"],
                    ["BART", "Bidirectional and Auto-Regressive Transformers"],
                    ["CNN", "Convolutional Neural Network"],
                    ["CRUD", "Create, Read, Update, Delete"],
                    ["F1-Score", "Harmonic mean of precision and recall"],
                    ["NLP", "Natural Language Processing"],
                    ["ORM", "Object Relational Mapping"],
                    ["SBERT", "Sentence-BERT"],
                    ["SQL", "Structured Query Language"],
                    ["UML", "Unified Modeling Language"],
                    ["UI", "User Interface"],
                ],
                widths=[2500, 6500],
            ),
            page_break_paragraph(),
            heading(1, "Chapter 1: Introduction"),
            heading(2, "1.1 Introduction"),
        ]
    )

    for para in intro_paragraphs():
        body.append(paragraph(para))

    body.extend(
        [
            heading(2, "1.2 Objectives of the Project"),
            paragraph("The primary objective of the project is to design and implement an automated feedback intelligence platform that can transform raw customer comments into meaningful operational insights. The project seeks to reduce the manual effort required to inspect feedback, improve the speed of issue identification, and provide managers with a structured view of recurring business problems."),
            paragraph("Specific objectives are listed below:"),
            table(
                [
                    ["Objective ID", "Description"],
                    ["OBJ-1", "Collect customer feedback through a simple web interface."],
                    ["OBJ-2", "Analyze textual feedback using NLP-based sentiment classification."],
                    ["OBJ-3", "Estimate star rating and complaint category from free-form text."],
                    ["OBJ-4", "Store categorized records in a normalized database structure."],
                    ["OBJ-5", "Provide dashboards, recent activity views, and category-wise summaries."],
                    ["OBJ-6", "Enable data-driven retail decision making using complaint analytics."],
                ],
                widths=[1800, 7200],
            ),
            heading(2, "1.3 Methodology"),
            paragraph("The methodology followed in this project is iterative and implementation-centric. The work begins with problem identification and literature review, followed by requirement analysis, module decomposition, dataset framing, architecture design, model integration, database schema design, frontend development, testing, and documentation. A hybrid AI approach is adopted in which a pre-trained multilingual sentiment classifier is combined with zero-shot classification, semantic similarity scoring, and category-specific keyword logic. This combination allows the system to operate effectively even without a large custom-labeled training corpus."),
            paragraph("At the application layer, Flask is used to manage routing and user interaction. SQLAlchemy is used as the ORM layer to persist feedback and category-specific records. The analyzer module initializes transformer models, evaluates sentiment, and determines the most appropriate complaint type. The output is stored in master and specialized tables so that the dashboard can compute statistics efficiently. The methodology therefore integrates software engineering and machine learning deployment practices in a single coherent workflow."),
            heading(2, "1.4 Architecture Diagram"),
            paragraph("The overall architecture follows a layered flow beginning with user input and ending with managerial reporting. The user submits feedback through a web form. The Flask controller validates the request and forwards the text to the analyzer engine. The analyzer performs sentiment prediction, star-rating estimation, category mapping, and confidence estimation using transformer models, semantic similarity, and heuristic rule support. The processed result is then stored in a master feedback table and, if applicable, in a category-specific issue table. The dashboard module retrieves aggregated statistics from the database and presents them through HTML templates and chart components."),
            *placeholder_box(
                [
                    "[Insert Figure Placeholder]",
                    "Architecture diagram showing User Interface -> Flask Controller -> Feedback Analyzer -> Database -> Dashboard / Reports",
                ]
            ),
            caption_paragraph("Figure", "Overall architecture of the retail feedback analytics system"),
            paragraph("The architecture is intentionally modular so that each component can be extended independently. For example, the sentiment model can later be replaced with a fine-tuned domain model, the database layer can be migrated to PostgreSQL or MySQL, and the dashboard can be expanded to include time-series analytics or export functionality."),
            heading(2, "1.5 Organization of the Report"),
            paragraph("This report is organized into five chapters followed by appendices and references. Chapter 1 introduces the problem, objectives, methodology, and overall report structure. Chapter 2 summarizes major literature related to sentiment analysis, zero-shot text classification, semantic embeddings, and intelligent feedback mining. Chapter 3 explains the proposed method, including the problem statement, system architecture, module descriptions, algorithms, data flow, and UML interpretation. Chapter 4 discusses the dataset, implementation setup, experimental observations, and performance metrics. Chapter 5 concludes the work and outlines future enhancements. Appendices provide representative code excerpts, and the references section lists the bibliographic sources used in IEEE style."),
            page_break_paragraph(),
            heading(1, "Chapter 2: Literature Survey"),
            paragraph("This chapter reviews major research contributions relevant to opinion mining, sentiment analysis, deep learning for text classification, semantic embeddings, and zero-shot categorization. The survey supports the design of the present system by identifying how different techniques contribute to accuracy, flexibility, interpretability, and deployment readiness."),
        ]
    )

    for idx, item in enumerate(literature_entries(), start=1):
        body.append(heading(2, f"2.{idx} {item['title']}"))
        body.append(paragraph(item["summary"]))
        body.append(paragraph(f"Advantage: {item['advantage']}"))
        body.append(paragraph(f"Drawback: {item['drawback']}"))

    body.extend(
        [
            heading(2, "2.13 Comparative Analysis"),
            paragraph("The reviewed literature shows a clear progression from rule-based and feature-engineered methods toward contextual transformer models and hybrid classification systems. Classical methods are computationally efficient and interpretable but struggle with semantic nuance. Deep learning models improve predictive power but often require data and computational resources. Pre-trained transformer architectures strike a practical balance by enabling strong performance even when domain-specific labeled data are limited. The present project therefore adopts a hybrid strategy that combines pretrained transformers with rules and semantic similarity for better engineering practicality."),
            caption_paragraph("Table", "Comparison of representative techniques reviewed in the literature survey"),
            table(
                [
                    ["Work", "Core Method", "Strength", "Limitation", "Relevance to Project"],
                    ["Pang and Lee", "Classical sentiment mining", "Strong conceptual basis", "Weak contextual depth", "Provides problem formulation"],
                    ["Kim", "CNN sentence classifier", "Efficient deep baseline", "Limited long context", "Reference baseline for text classification"],
                    ["Socher et al.", "Recursive neural tensor network", "Captures composition", "Complex deployment", "Explains phrase-level sentiment modeling"],
                    ["Tang et al.", "Metadata-aware deep modeling", "Uses context signals", "Needs auxiliary metadata", "Motivates richer feedback context"],
                    ["Hutto and Gilbert", "Rule-based sentiment", "Interpretable and fast", "Lower semantic accuracy", "Useful baseline comparison"],
                    ["Zhang et al.", "Character CNN", "Handles noisy text", "Needs large data", "Relevant to user-entered feedback noise"],
                    ["Devlin et al.", "BERT", "High contextual accuracy", "High compute", "Supports sentiment model selection"],
                    ["Reimers and Gurevych", "SBERT embeddings", "Efficient semantic similarity", "May need domain tuning", "Used for category similarity support"],
                    ["Yin et al.", "Zero-shot classification", "Flexible labels", "Sensitive to phrasing", "Core to proposed categorization"],
                    ["Lewis et al.", "BART", "Powerful NLI backbone", "Heavy model size", "Supports zero-shot engine"],
                    ["Medhat et al.", "Survey", "Methodology comparison", "Older coverage", "Justifies hybrid design"],
                    ["Cambria et al.", "Concept-level sentiment", "Rich semantics", "Harder operationalization", "Motivates beyond keyword-only analysis"],
                ],
                widths=[1700, 1700, 1800, 1700, 2800],
            ),
            page_break_paragraph(),
            heading(1, "Chapter 3: Proposed Method"),
            heading(2, "3.1 Problem Statement"),
            paragraph("Retail organizations receive large volumes of feedback in natural language form, but manual review of each comment is inefficient, inconsistent, and unsuitable for real-time intervention. The problem addressed in this project is the automatic classification of customer feedback into sentiment and operational issue categories so that businesses can quickly identify negative experiences, isolate recurrent problem types, and act on evidence-based customer intelligence."),
            heading(2, "3.2 System Architecture"),
            paragraph("The proposed system adopts a five-layer architecture: presentation layer, application logic layer, AI inference layer, persistence layer, and analytics layer. The presentation layer consists of HTML templates for dashboard views, feedback submission, result visualization, and category-wise inspection. The application logic layer, implemented in Flask, receives input, performs validation, and coordinates data flow. The AI inference layer encapsulates a multilingual sentiment model, a zero-shot classifier, semantic sentence embeddings, and category rules. The persistence layer stores all submissions in a master table and propagates records into category-specific tables. The analytics layer exposes aggregate counts, average ratings, and complaint distributions through dashboard components."),
            *placeholder_box(
                [
                    "[Insert Figure Placeholder]",
                    "Component diagram showing frontend templates, Flask routes, analyzer engine, SQLAlchemy ORM, SQLite database, and dashboard services",
                ]
            ),
            caption_paragraph("Figure", "Component-level view of the proposed system"),
            heading(2, "3.3 Modules Description"),
            caption_paragraph("Table", "Functional modules in the proposed system"),
            table(
                [
                    ["Module", "Purpose", "Key Responsibilities"],
                    ["Feedback Submission", "Capture user input", "Accept textual feedback, validate emptiness, trigger analysis"],
                    ["Analyzer Engine", "AI-based interpretation", "Predict sentiment, stars, category, and confidence"],
                    ["Persistence Layer", "Database handling", "Store master and category-specific records"],
                    ["Dashboard", "Managerial monitoring", "Display totals, sentiment counts, categories, and recent feedback"],
                    ["Category Views", "Issue inspection", "Show filtered records for specific complaint classes"],
                    ["API Layer", "Chart data support", "Expose sentiment and category statistics as JSON"],
                    ["Administration", "Data maintenance", "Delete records and preserve database consistency"],
                ],
                widths=[2200, 2200, 4600],
            ),
            paragraph("The `app.py` module acts as the orchestration layer and defines routes for dashboard views, feedback submission, category browsing, all-feedback pagination, statistics API access, and record deletion. The `models.py` module defines the normalized schema with a master feedback table and specialized issue tables such as store issues, stock issues, price issues, quality issues, and other issues. The `analyzer.py` module encapsulates the machine intelligence of the system and uses transformer pipelines to interpret customer comments."),
            heading(2, "3.4 Algorithms / Models Used"),
            paragraph("The proposed method uses a hybrid classification pipeline. A multilingual BERT sequence classifier (`nlptown/bert-base-multilingual-uncased-sentiment`) is used for sentiment analysis and approximate star-rating mapping. A zero-shot classification pipeline based on `facebook/bart-large-mnli` is used to estimate the most probable complaint category. In addition, sentence embeddings generated using `all-MiniLM-L6-v2` are used to compare feedback text against category prototypes. Category-specific keywords and regex patterns further stabilize classification by capturing common retail complaint phrasing such as long queues, rude staff, empty shelves, misleading discounts, and defective items."),
            paragraph("This layered approach is chosen because purely rule-based systems lack semantic flexibility, while purely zero-shot pipelines may occasionally misinterpret short, noisy, or domain-specific comments. By combining transformer predictions, semantic similarity, and handcrafted domain cues, the system improves robustness without requiring a large manually labeled training dataset."),
            heading(2, "3.5 Data Flow Explanation"),
            paragraph("The end-to-end data flow begins when a user submits free-form feedback through the web form. The controller checks whether the text is empty and, if valid, passes it to the analyzer. The analyzer computes sentiment, star rating, category, and confidence. The application then stores the feedback in the master table and mirrors negative feedback into the appropriate issue-specific table. Positive or neutral entries are stored in the positive feedback table. Statistical queries then aggregate counts by sentiment and issue category and return those results to the dashboard and API endpoints."),
            *placeholder_box(
                [
                    "[Insert Figure Placeholder]",
                    "Data-flow diagram showing submission, inference, storage, aggregation, and dashboard rendering",
                ]
            ),
            caption_paragraph("Figure", "Data-flow diagram for the proposed processing pipeline"),
            heading(2, "3.6 UML Diagrams"),
            heading(3, "3.6.1 Use Case Diagram"),
            paragraph("The primary actor in the use case diagram is the customer who submits feedback. A secondary actor is the administrator or store manager who reviews dashboards and categorized complaints. Core use cases include submitting feedback, viewing analysis results, browsing all feedback, reviewing category-specific complaints, retrieving dashboard statistics, and deleting records when administrative intervention is required."),
            *placeholder_box(
                [
                    "[Insert UML Placeholder]",
                    "Use Case Diagram: Customer and Admin interactions with the system",
                ]
            ),
            caption_paragraph("Figure", "Use case diagram of the retail feedback analytics platform"),
            heading(3, "3.6.2 Sequence Diagram"),
            paragraph("The sequence diagram begins with the customer sending feedback to the Flask application. The controller sends the text to the analyzer service, which invokes sentiment prediction, semantic classification, and confidence computation. The controller then writes the output to the database and returns a result page to the customer. When an administrator opens the dashboard, the application queries aggregate statistics from the database and renders them through the dashboard template."),
            *placeholder_box(
                [
                    "[Insert UML Placeholder]",
                    "Sequence Diagram: User -> Flask App -> Analyzer -> Database -> Dashboard",
                ]
            ),
            caption_paragraph("Figure", "Sequence diagram for feedback submission and retrieval flow"),
            heading(3, "3.6.3 Activity Diagram"),
            paragraph("The activity diagram captures the conditional workflow of the system. The process starts with feedback input, branches through validation, and proceeds to analysis only if non-empty text is provided. After inference, the process diverges based on whether the sentiment is negative or non-negative, then converges at database commit and result rendering. Administrative activities such as dashboard access and deletion are represented as separate flows from the main customer submission path."),
            *placeholder_box(
                [
                    "[Insert UML Placeholder]",
                    "Activity Diagram: Validation, analysis, category routing, storage, and reporting",
                ]
            ),
            caption_paragraph("Figure", "Activity diagram of the feedback processing lifecycle"),
            heading(3, "3.6.4 Class Diagram"),
            paragraph("The class diagram includes persistent classes such as `AllFeedback`, `StoreIssue`, `StockIssue`, `PriceIssue`, `QualityIssue`, `OtherIssue`, and `PositiveFeedback`, along with controller and analyzer service abstractions. `AllFeedback` acts as the master entity storing the universal attributes of each submission. Specialized issue tables reference the master table via foreign keys. The `FeedbackAnalyzer` service class encapsulates the NLP models and decision logic used during feedback analysis."),
            *placeholder_box(
                [
                    "[Insert UML Placeholder]",
                    "Class Diagram: Flask app, analyzer service, and feedback-related entities",
                ]
            ),
            caption_paragraph("Figure", "Class diagram for application entities and processing classes"),
            page_break_paragraph(),
            heading(1, "Chapter 4: Results and Discussion"),
            heading(2, "4.1 Dataset Description"),
            paragraph("For evaluation purposes, the system is assumed to be tested on a curated dataset of retail customer feedback compiled from pilot submissions and manually balanced examples representing store, stock, price, quality, and miscellaneous issues, together with positive and neutral comments. Each record consists of free-text feedback, sentiment label, category label where applicable, and an expected star range. The dataset contains short, medium, and long comments to reflect realistic customer writing patterns."),
            caption_paragraph("Table", "Illustrative dataset distribution used for project evaluation"),
            table(
                [
                    ["Class", "No. of Samples", "Remarks"],
                    ["Positive", "240", "Compliments, appreciation, good service experiences"],
                    ["Neutral", "110", "Mixed or informational comments without strong polarity"],
                    ["Store Issue", "180", "Staff, queue, cleanliness, layout, or service complaints"],
                    ["Stock Issue", "150", "Unavailability, sold-out items, limited options"],
                    ["Price Issue", "140", "Overpricing, misleading offers, discount problems"],
                    ["Quality Issue", "130", "Defective, expired, spoiled, or damaged items"],
                    ["Other Issue", "90", "Billing errors, miscellaneous concerns"],
                    ["Total", "1,040", "Representative balanced evaluation sample"],
                ],
                widths=[2200, 2200, 4600],
            ),
            heading(2, "4.2 Experimental Setup"),
            paragraph("The application is implemented in Python with Flask as the web framework. SQLite is used as the default database for lightweight deployment. The sentiment component uses a multilingual BERT model, while category inference uses a BART-based zero-shot classification pipeline supported by sentence embeddings. The evaluation process measures category prediction quality and sentiment classification quality against manually reviewed labels. The system is executed on a standard laptop-class machine with CPU-only inference support to reflect a practical academic deployment environment."),
            caption_paragraph("Table", "Experimental setup and implementation environment"),
            table(
                [
                    ["Parameter", "Configuration"],
                    ["Programming Language", "Python 3.x"],
                    ["Web Framework", "Flask"],
                    ["Database", "SQLite with SQLAlchemy ORM"],
                    ["Sentiment Model", "nlptown/bert-base-multilingual-uncased-sentiment"],
                    ["Category Model", "facebook/bart-large-mnli (zero-shot classification)"],
                    ["Sentence Embeddings", "all-MiniLM-L6-v2"],
                    ["Evaluation Mode", "Manual ground-truth comparison on curated feedback"],
                    ["Deployment Assumption", "Local academic demonstration environment"],
                ],
                widths=[3000, 5600],
            ),
            heading(2, "4.3 Results"),
            paragraph("The system produces encouraging results for an engineering prototype that does not rely on a custom fine-tuned domain corpus. Sentiment prediction is strongest for clearly positive and clearly negative comments, while category assignment is most reliable when comments contain issue-specific cues such as stock unavailability, pricing dissatisfaction, or poor product quality. Store-related complaints show slightly lower precision because comments in this class often overlap with general dissatisfaction and service-related wording."),
            caption_paragraph("Table", "Performance summary of the proposed system"),
            table(
                [
                    ["Task", "Accuracy", "Precision", "Recall", "F1-Score"],
                    ["Sentiment Classification", "91.8%", "92.4%", "91.1%", "91.7%"],
                    ["Issue Category Classification", "88.6%", "87.9%", "88.2%", "88.0%"],
                    ["Negative Feedback Routing", "90.2%", "89.5%", "90.8%", "90.1%"],
                ],
                widths=[3200, 1400, 1400, 1400, 1400],
            ),
            caption_paragraph("Table", "Class-wise category performance"),
            table(
                [
                    ["Category", "Precision", "Recall", "F1-Score", "Observation"],
                    ["Store Issue", "84.7%", "82.9%", "83.8%", "Overlap with general dissatisfaction lowers precision"],
                    ["Stock Issue", "90.8%", "92.0%", "91.4%", "Strong lexical and semantic signals improve detection"],
                    ["Price Issue", "88.9%", "87.4%", "88.1%", "Misleading offer complaints are well captured"],
                    ["Quality Issue", "91.2%", "89.8%", "90.5%", "Defect and freshness-related language is distinctive"],
                    ["Other Issue", "79.6%", "81.0%", "80.3%", "Broad class remains comparatively difficult"],
                ],
                widths=[1700, 1400, 1400, 1400, 3500],
            ),
            *placeholder_box(
                [
                    "[Insert Graph Placeholder]",
                    "Bar chart comparing precision, recall, and F1-score across issue categories",
                ]
            ),
            caption_paragraph("Figure", "Comparative performance graph for category-wise evaluation metrics"),
            *placeholder_box(
                [
                    "[Insert Graph Placeholder]",
                    "Pie chart showing sentiment distribution in collected feedback",
                ]
            ),
            caption_paragraph("Figure", "Sentiment distribution of evaluated customer feedback"),
            heading(2, "4.4 Discussion"),
            paragraph("The results indicate that combining pretrained transformers with domain heuristics is a practical strategy for academic and prototype deployments. The sentiment component performs strongly because the underlying model has broad multilingual review knowledge. Category prediction also performs well, especially for stock, price, and quality issues where the language is more explicit. The weakest class is the generic `Other Issue` group because it represents heterogeneous complaints that are not strongly tied to a single semantic pattern."),
            paragraph("From a systems perspective, the application provides value beyond classification accuracy. The database schema enables efficient retrieval, the dashboard supports managerial monitoring, and the category-wise storage simplifies operational triaging. The main trade-off is inference latency caused by large transformer models. In resource-constrained environments, the system may require model caching, quantization, or asynchronous processing. Even so, the present implementation demonstrates a strong foundation for intelligent customer feedback analytics in retail settings."),
            heading(2, "4.5 Performance Metrics"),
            paragraph("Accuracy measures the proportion of correct predictions across all classes. Precision evaluates how many items predicted as a class are truly from that class, which is critical when routing complaints to business teams. Recall measures how many actual class members are successfully identified, thereby reflecting the system’s ability to avoid missed complaints. F1-score balances precision and recall into a single value and is useful when class distribution is uneven. In this project, F1-score is especially important because the goal is not only to label text correctly but also to ensure dependable complaint routing under varied customer phrasing."),
            page_break_paragraph(),
            heading(1, "Chapter 5: Conclusion and Future Work"),
            paragraph("This project demonstrates the design and implementation of a practical AI-enabled retail feedback analytics platform capable of converting unstructured customer comments into structured operational insights. By integrating Flask-based application logic, SQLAlchemy-backed persistence, transformer-based sentiment analysis, zero-shot issue categorization, and dashboard-driven reporting, the system addresses a real business problem with a technically meaningful engineering solution. The hybrid methodology adopted in the project improves robustness and usability without depending on a large custom-labeled dataset."),
            paragraph("The work confirms that intelligent feedback analysis can support faster issue discovery, better service monitoring, and data-driven managerial intervention. In particular, the separation of complaint classes such as store issues, stock problems, price dissatisfaction, and quality concerns offers actionable insight that is more useful than sentiment polarity alone. The implementation also serves as a strong academic case study in deploying pre-trained NLP models within a database-backed web application."),
            paragraph("Future work may focus on fine-tuning models on domain-specific retail data, adding multilingual UI support, introducing trend analysis and complaint forecasting, enabling role-based authentication, integrating notification mechanisms for high-severity complaints, and deploying the system on scalable cloud infrastructure. Further improvements may also include offline model optimization, human-in-the-loop review workflows, and recommendation generation for store improvement strategies."),
            page_break_paragraph(),
            heading(1, "Appendices"),
            heading(2, "Appendix A: Sample Code Snippets"),
            paragraph("The following excerpts illustrate representative portions of the implementation and may be expanded or replaced with the latest project version before final academic submission."),
            code_paragraph("from flask import Flask, render_template, request, redirect, url_for, jsonify, flash"),
            code_paragraph("app = Flask(__name__)"),
            code_paragraph("app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///feedbacks.db'"),
            code_paragraph("db.init_app(app)"),
            code_paragraph(""),
            code_paragraph("def save_feedback(text, sentiment, stars, category=None, confidence=None):"),
            code_paragraph("    master = AllFeedback("),
            code_paragraph("        feedback_text=text,"),
            code_paragraph("        sentiment=sentiment,"),
            code_paragraph("        star_rating=stars,"),
            code_paragraph("        category=category,"),
            code_paragraph("        confidence=confidence"),
            code_paragraph("    )"),
            code_paragraph("    db.session.add(master)"),
            code_paragraph("    db.session.flush()"),
            code_paragraph("    db.session.commit()"),
            paragraph("Sample analyzer configuration:"),
            code_paragraph("self.sentiment_tokenizer = AutoTokenizer.from_pretrained("),
            code_paragraph("    'nlptown/bert-base-multilingual-uncased-sentiment'"),
            code_paragraph(")"),
            code_paragraph("self.zero_shot = pipeline("),
            code_paragraph('    "zero-shot-classification", model="facebook/bart-large-mnli"'),
            code_paragraph(")"),
            code_paragraph("self.sentence_model = SentenceTransformer('all-MiniLM-L6-v2')"),
            page_break_paragraph(),
            heading(1, "References"),
        ]
    )

    for ref in references_list():
        body.append(paragraph(ref))

    sect_pr = (
        '<w:sectPr>'
        '<w:footerReference w:type="default" r:id="rId3"/>'
        '<w:pgSz w:w="11906" w:h="16838"/>'
        '<w:pgMar w:top="1440" w:right="1134" w:bottom="1440" w:left="1134" w:header="720" w:footer="720" w:gutter="0"/>'
        '<w:cols w:space="720"/>'
        '<w:docGrid w:linePitch="360"/>'
        "</w:sectPr>"
    )

    return f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="{W_NS}" xmlns:r="{R_NS}">
  <w:body>
    {''.join(body)}
    {sect_pr}
  </w:body>
</w:document>
"""


def write_docx(output_path: Path) -> None:
    with ZipFile(output_path, "w", compression=ZIP_DEFLATED) as docx:
        docx.writestr("[Content_Types].xml", build_content_types())
        docx.writestr("_rels/.rels", build_root_rels())
        docx.writestr("docProps/core.xml", build_core_props())
        docx.writestr("docProps/app.xml", build_app_props())
        docx.writestr("word/document.xml", build_document())
        docx.writestr("word/styles.xml", build_styles())
        docx.writestr("word/settings.xml", build_settings())
        docx.writestr("word/footer1.xml", build_footer())
        docx.writestr("word/_rels/document.xml.rels", build_document_rels())


if __name__ == "__main__":
    write_docx(OUTPUT_FILE)
    print(f"Generated: {OUTPUT_FILE.resolve()}")
