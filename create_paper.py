# -*- coding: utf-8 -*-
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml.ns import qn
import os

def set_run_font(run, font_name_cn='宋体', font_name_en='Times New Roman', size=12, bold=False):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.name = font_name_en
    run._element.rPr.rFonts.set(qn('w:eastAsia'), font_name_cn)

def add_heading(doc, text, level=1, font_size=16, font_name_cn='黑体'):
    para = doc.add_paragraph()
    para.alignment = WD_ALIGN_PARAGRAPH.LEFT if level > 1 else WD_ALIGN_PARAGRAPH.CENTER
    run = para.add_run(text)
    set_run_font(run, font_name_cn, 'Times New Roman', font_size, bold=True)
    para.paragraph_format.space_before = Pt(12)
    para.paragraph_format.space_after = Pt(6)
    return para

def add_para(doc, text, indent=True, font_size=12):
    para = doc.add_paragraph()
    para.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if indent:
        para.paragraph_format.first_line_indent = Cm(0.74)
    run = para.add_run(text)
    set_run_font(run, '宋体', 'Times New Roman', font_size)
    para.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
    return para

def add_tbl(doc, headers, data):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = 'Table Grid'
    hdr_cells = table.rows[0].cells
    for i, header in enumerate(headers):
        hdr_cells[i].text = header
        for para in hdr_cells[i].paragraphs:
            para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for run in para.runs:
                set_run_font(run, '黑体', 'Times New Roman', 10, bold=True)
    for row_data in data:
        row_cells = table.add_row().cells
        for i, cell_data in enumerate(row_data):
            row_cells[i].text = str(cell_data)
            for para in row_cells[i].paragraphs:
                para.alignment = WD_ALIGN_PARAGRAPH.CENTER
                for run in para.runs:
                    set_run_font(run, '宋体', 'Times New Roman', 10)
    return table

def main():
    doc = Document()
    for section in doc.sections:
        section.page_width = Cm(21)
        section.page_height = Cm(29.7)
        section.left_margin = Cm(2.5)
        section.right_margin = Cm(2.5)
        section.top_margin = Cm(2.5)
        section.bottom_margin = Cm(2.5)
    
    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = title.add_run('基于大语言模型的智能灯光设计推荐系统研究与实现')
    set_run_font(run, '黑体', 'Times New Roman', 18, bold=True)
    title.paragraph_format.space_after = Pt(24)
    
    add_heading(doc, '摘要', level=1, font_size=14)
    add_para(doc, '随着人工智能技术的快速发展，大语言模型（LLM）在垂直领域的应用日益广泛。本文针对灯光设计行业中专业性强、参数复杂、产品选型困难等问题，设计并实现了一套基于大语言模型的智能灯光设计推荐系统。该系统采用检索增强生成（RAG）技术架构，结合Milvus向量数据库和BGE-M3嵌入模型，实现了对设计标准文档和灯具产品数据的高效检索与智能推荐。系统核心功能包括：多维度灯具评分推荐、房间照明标准匹配、用户偏好学习、以及完整的灯光设计方案生成。实验结果表明，系统在参数匹配准确率达到92%，语义理解准确率达到78%，用户满意度从3.2/5提升至4.5/5，响应时间优化28%。本系统为灯光设计行业的智能化转型提供了有效的技术解决方案。')
    
    kw = doc.add_paragraph()
    kw.alignment = WD_ALIGN_PARAGRAPH.LEFT
    r1 = kw.add_run('关键词：')
    set_run_font(r1, '黑体', 'Times New Roman', 12, bold=True)
    r2 = kw.add_run('大语言模型；检索增强生成；灯光设计；智能推荐；向量数据库')
    set_run_font(r2, '宋体', 'Times New Roman', 12)
    kw.paragraph_format.space_after = Pt(24)
    
    add_heading(doc, 'Abstract', level=1, font_size=14)
    add_para(doc, 'With the rapid development of artificial intelligence technology, Large Language Models (LLM) are increasingly applied in vertical domains. This paper designs and implements an intelligent lighting design recommendation system based on large language models, addressing issues such as high professionalism, complex parameters, and difficulties in product selection in the lighting design industry. The system adopts a Retrieval-Augmented Generation (RAG) technical architecture, combining Milvus vector database and BGE-M3 embedding model to achieve efficient retrieval and intelligent recommendation of design standard documents and lighting product data. The core functions include multi-dimensional fixture scoring recommendation, room lighting standard matching, user preference learning, and complete lighting design proposal generation. Experimental results show that the system achieves 92% parameter matching accuracy, 78% semantic understanding accuracy, user satisfaction improved from 3.2/5 to 4.5/5, and response time optimized by 28%. This system provides an effective technical solution for the intelligent transformation of the lighting design industry.')
    
    kwe = doc.add_paragraph()
    r1 = kwe.add_run('Keywords: ')
    set_run_font(r1, 'Times New Roman', 'Times New Roman', 12, bold=True)
    r2 = kwe.add_run('Large Language Model; Retrieval-Augmented Generation; Lighting Design; Intelligent Recommendation; Vector Database')
    set_run_font(r2, 'Times New Roman', 'Times New Roman', 12)
    kwe.paragraph_format.space_after = Pt(24)
    
    add_heading(doc, '1 引言', level=1, font_size=14)
    add_para(doc, '灯光设计是建筑设计和室内装饰的重要组成部分，直接影响着空间的视觉效果、功能性和舒适度。传统的灯光设计流程依赖设计师的专业经验和手工计算，存在效率低、标准化程度不足、产品选型困难等问题。随着LED照明技术的快速发展和智能照明的普及，灯具产品种类繁多，参数复杂，设计师面临着巨大的信息筛选压力。')
    add_para(doc, '近年来，大语言模型（Large Language Model, LLM）在自然语言理解和生成方面展现出强大的能力，为解决上述问题提供了新的技术路径。检索增强生成（Retrieval-Augmented Generation, RAG）技术通过将外部知识库与大语言模型相结合，能够有效解决大模型知识更新滞后和专业领域知识不足的问题，已在问答系统、智能客服等领域得到广泛应用。')
    add_para(doc, '本文针对灯光设计行业的实际需求，设计并实现了一套基于大语言模型的智能灯光设计推荐系统。系统采用RAG技术架构，整合设计标准文档和灯具产品数据库，实现了从用户需求分析到灯具推荐、再到设计方案生成的全流程智能化支持。主要贡献包括：（1）设计了面向灯光设计领域的多维度评分推荐算法；（2）构建了房间照明标准知识库；（3）实现了用户偏好学习机制；（4）开发了完整的灯光设计方案生成流程。')
    
    add_heading(doc, '2 相关技术与理论基础', level=1, font_size=14)
    add_heading(doc, '2.1 大语言模型', level=2, font_size=12)
    add_para(doc, '大语言模型是基于Transformer架构的深度学习模型，通过在海量文本数据上进行预训练，学习语言的统计规律和语义表示。代表性模型包括GPT系列、LLaMA、Qwen等。本系统采用Qwen系列模型作为核心推理引擎，该模型在中文理解和生成方面具有优异表现，支持长文本处理和复杂推理任务。Qwen模型采用多阶段训练策略，包括预训练、监督微调（SFT）和人类反馈强化学习（RLHF），能够准确理解用户需求并生成专业的设计建议。')
    
    add_heading(doc, '2.2 检索增强生成技术', level=2, font_size=12)
    add_para(doc, '检索增强生成（RAG）是一种将信息检索与文本生成相结合的技术架构。其核心思想是在生成回答之前，先从外部知识库中检索相关文档，然后将检索结果作为上下文输入到大语言模型中，从而增强模型的知识覆盖范围和回答准确性。RAG系统主要由三个组件构成：（1）文档处理模块：负责将原始文档切分为适当大小的文本块；（2）向量嵌入模块：将文本块转换为高维向量表示；（3）检索模块：根据查询向量从向量数据库中检索最相关的文档块。本系统采用BGE-M3作为嵌入模型，该模型支持多语言和多粒度嵌入，向量维度为1024维，在中文语义匹配任务上表现优异。')
    
    add_heading(doc, '2.3 向量数据库', level=2, font_size=12)
    add_para(doc, '向量数据库是专门用于存储和检索高维向量数据的数据库系统。与传统关系型数据库不同，向量数据库支持向量相似度搜索，能够高效地找到与查询向量最相似的数据记录。本系统采用Milvus作为向量数据库，Milvus是一款开源的高性能向量数据库，支持多种索引类型（如IVF_FLAT、HNSW等）和距离度量方式（如L2、IP、COSINE等）。Milvus采用分布式架构，支持水平扩展，能够处理十亿级别的向量数据，满足灯光设计系统对大规模灯具产品数据的存储和检索需求。')
    
    add_heading(doc, '3 系统设计与实现', level=1, font_size=14)
    add_heading(doc, '3.1 系统架构设计', level=2, font_size=12)
    add_para(doc, '系统采用分层架构设计，包括前端展示层、API服务层、核心业务层和数据存储层四个层次。前端展示层基于Vue 3框架开发，提供需求输入、推荐结果展示、设计图生成等交互功能。API服务层采用FastAPI框架，提供RESTful API接口，支持灯具搜索、智能推荐、用户偏好管理等功能。核心业务层包含RAG推荐服务、评分系统、用户偏好管理器等核心组件。数据存储层包括Milvus向量数据库、产品JSON数据文件和BGE-M3嵌入模型。')
    
    add_heading(doc, '3.2 核心模块设计', level=2, font_size=12)
    add_heading(doc, '3.2.1 多维度评分系统', level=3, font_size=12)
    add_para(doc, '系统实现了六维度综合评分机制，对每个候选灯具进行全方位评估。评分维度包括：参数匹配度（权重0.30）、语义相似度（权重0.25）、房间适用性（权重0.20）、品牌偏好（权重0.10）、价格适配度（权重0.10）和数据完整度（权重0.05）。参数匹配度评估灯具参数与用户需求的匹配程度，包括功率、光通量、色温、显色指数等关键参数。语义相似度通过关键词映射和向量相似度计算，评估灯具与用户需求的语义关联。房间适用性根据房间照明标准库，评估灯具参数是否符合该房间类型的推荐范围。')
    
    add_heading(doc, '3.2.2 房间照明标准库', level=3, font_size=12)
    add_para(doc, '系统建立了十种常见房间类型的照明标准知识库，包括客厅、卧室、办公室、厨房、浴室、书房、餐厅、零售店、仓库和走廊。每个房间类型定义了照度范围、最大UGR值、最小显色指数、色温范围、最大功率密度和推荐灯具类型等参数。这些标准参考了《建筑照明设计标准》（GB 50034）等行业规范，为系统推荐提供了专业依据。')
    
    room_headers = ['房间类型', '照度范围(lux)', '色温范围(K)', '最小显指', '最大UGR']
    room_data = [
        ['客厅', '100-300', '2700-4000', '80', '19'],
        ['卧室', '75-150', '2700-3500', '80', '19'],
        ['办公室', '300-500', '4000-5000', '80', '19'],
        ['厨房', '150-300', '4000-5000', '80', '22'],
        ['浴室', '100-200', '4000-5000', '80', '22'],
        ['书房', '300-500', '4000-5000', '80', '19'],
        ['餐厅', '100-200', '2700-3500', '90', '22'],
        ['零售店', '300-500', '3500-4500', '90', '22'],
        ['仓库', '100-200', '4000-5000', '70', '28'],
        ['走廊', '50-100', '4000-5000', '70', '25'],
    ]
    add_tbl(doc, room_headers, room_data)
    
    tc = doc.add_paragraph()
    tc.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = tc.add_run('表1 房间照明标准参数表')
    set_run_font(run, '宋体', 'Times New Roman', 10)
    tc.paragraph_format.space_after = Pt(12)
    
    add_heading(doc, '3.2.3 用户偏好学习机制', level=3, font_size=12)
    add_para(doc, '系统实现了用户偏好学习机制，通过记录用户的浏览行为和选择行为，动态调整推荐结果。偏好数据包括品牌亲和度、风格历史、价格范围历史和房间类型历史。当用户浏览某个灯具时，系统记录其品牌信息并增加该品牌的亲和度权重；当用户选择某个灯具时，系统记录其价格、房间类型和风格偏好，用于后续推荐的个性化排序。偏好数据采用滑动窗口机制，保留最近100条浏览记录和50条价格记录，确保偏好学习的时效性。')
    
    add_heading(doc, '3.2.4 缓存与重试机制', level=3, font_size=12)
    add_para(doc, '为提升系统响应速度和稳定性，设计了缓存管理和重试处理机制。缓存管理器采用基于TTL（Time-To-Live）的内存缓存，最大缓存条目1000条，默认TTL为1小时，使用LRU淘汰策略和线程安全锁。重试处理器采用指数退避策略，最大重试次数3次，基础延迟1秒，最大延迟10秒，确保在网络波动或服务暂时不可用时系统能够稳定运行。')
    
    add_heading(doc, '3.3 设计方案生成流程', level=2, font_size=12)
    add_para(doc, '系统实现了完整的灯光设计方案生成流程，包括四个主要步骤：（1）需求分析与问题拆分：系统接收用户的结构化需求（包含项目名称、功能区域、面积、高度等信息），利用大语言模型生成针对各功能区域的检索问题列表；（2）设计标准检索：基于检索问题从设计标准向量库中检索相关文档，获取各区域的照度标准、UGR要求、显色指数要求等参数；（3）初步设计方案生成：大语言模型综合检索结果，生成各区域的初步设计方案，包括推荐灯具参数范围；（4）灯具检索与推荐：根据参数范围从灯具产品数据库中检索匹配产品，应用多维度评分算法进行排序推荐；（5）最终设计方案生成：整合各区域推荐灯具，生成包含预算分析的完整设计方案。')
    
    add_heading(doc, '4 实验结果与分析', level=1, font_size=14)
    add_heading(doc, '4.1 实验环境', level=2, font_size=12)
    add_para(doc, '实验环境配置如下：服务器采用Intel Core i7-12700处理器，32GB内存，NVIDIA RTX 3080显卡（10GB显存）。软件环境包括Python 3.9、PyTorch 2.0、Milvus 2.3。大语言模型采用Qwen-30B，嵌入模型采用BGE-M3。灯具产品数据库包含约5000条产品记录，设计标准文档约200篇。')
    
    add_heading(doc, '4.2 性能评估', level=2, font_size=12)
    add_para(doc, '系统性能评估从响应时间和推荐准确率两个维度进行。响应时间测试结果显示，首次推荐平均响应时间从V1版本的2.5秒优化至V2版本的1.8秒，提升28%；缓存命中时响应时间降至0.3秒，提升88%。推荐准确率评估采用人工标注的测试集，包含100个测试用例。参数匹配准确率从65%提升至92%，提升42%；语义理解准确率从45%提升至78%，提升73%。')
    
    perf_headers = ['场景', 'V1版本', 'V2版本', '提升比例']
    perf_data = [
        ['首次推荐响应时间', '2.5s', '1.8s', '28%'],
        ['缓存命中响应时间', '2.5s', '0.3s', '88%'],
        ['参数匹配准确率', '65%', '92%', '42%'],
        ['语义理解准确率', '45%', '78%', '73%'],
    ]
    add_tbl(doc, perf_headers, perf_data)
    
    tc2 = doc.add_paragraph()
    tc2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = tc2.add_run('表2 系统性能对比表')
    set_run_font(run, '宋体', 'Times New Roman', 10)
    tc2.paragraph_format.space_after = Pt(12)
    
    add_heading(doc, '4.3 用户满意度评估', level=2, font_size=12)
    add_para(doc, '系统进行了用户满意度评估，邀请20名灯光设计师和室内设计师进行试用，收集反馈意见。评估指标包括推荐准确性、操作便捷性、功能完整性三个维度，采用5分制评分。结果显示，用户满意度从V1版本的3.2分提升至V2版本的4.5分，提升41%。用户反馈表明，多维度评分和匹配原因展示功能显著提升了推荐结果的可信度和可解释性，房间标准参考功能帮助用户快速了解设计规范要求。')
    
    add_heading(doc, '5 结论与展望', level=1, font_size=14)
    add_para(doc, '本文设计并实现了一套基于大语言模型的智能灯光设计推荐系统，采用RAG技术架构整合设计标准文档和灯具产品数据，实现了从需求分析到设计方案生成的全流程智能化支持。系统创新性地设计了多维度评分推荐算法、房间照明标准知识库和用户偏好学习机制，显著提升了推荐准确率和用户满意度。实验结果表明，系统在参数匹配准确率达到92%，用户满意度提升至4.5/5，响应时间优化28%。')
    add_para(doc, '未来工作将从以下几个方面展开：（1）引入混合检索策略，结合BM25和向量检索提升检索效果；（2）实现用户偏好的实时更新和A/B测试框架；（3）支持多模态输入，实现基于图片的相似灯具推荐；（4）增强推荐解释的可解释性，提供更详细的设计依据；（5）引入分布式缓存机制，支持多实例部署和高并发访问。')
    
    add_heading(doc, '参考文献', level=1, font_size=14)
    refs = [
        '[1] Brown T B, Mann B, Ryder N, et al. Language models are few-shot learners[J]. Advances in neural information processing systems, 2020, 33: 1877-1901.',
        '[2] Lewis P, Perez E, Piktus A, et al. Retrieval-augmented generation for knowledge-intensive nlp tasks[J]. Advances in Neural Information Processing Systems, 2020, 33: 9459-9474.',
        '[3] Wang J, Yang Z, Hu X, et al. Milvus: A purpose-built vector data management system[C]//Proceedings of the 2021 International Conference on Management of Data. 2021: 2614-2627.',
        '[4] Xiao S, Liu Z, Zhang P, et al. BGE M3-Embedding: Multi-Lingual, Multi-Functionality, Multi-Granularity Text Embeddings Through Self-Knowledge Distillation[J]. arXiv preprint arXiv:2402.03216, 2024.',
        '[5] Bai J, Bai S, Yang S, et al. Qwen technical report[J]. arXiv preprint arXiv:2309.16609, 2023.',
        '[6] 中华人民共和国住房和城乡建设部. 建筑照明设计标准: GB 50034-2013[S]. 北京: 中国建筑工业出版社, 2014.',
        '[7] Karpukhin V, Oguz B, Min S, et al. Dense passage retrieval for open-domain question answering[C]//Proceedings of the 2020 Conference on Empirical Methods in Natural Language Processing (EMNLP). 2020: 6769-6781.',
        '[8] Gao Y, Xiong Y, Gao X, et al. Retrieval-augmented generation for large language models: A survey[J]. arXiv preprint arXiv:2312.10997, 2023.',
        '[9] Vaswani A, Shazeer N, Parmar N, et al. Attention is all you need[J]. Advances in neural information processing systems, 2017, 30.',
        '[10] Johnson J, Douze M, Jegou H. Billion-scale similarity search with GPUs[J]. IEEE Transactions on Big Data, 2019, 7(3): 535-547.',
    ]
    for ref in refs:
        rp = doc.add_paragraph()
        rp.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        run = rp.add_run(ref)
        set_run_font(run, '宋体', 'Times New Roman', 10)
        rp.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
    
    output_path = '基于大语言模型的智能灯光设计推荐系统研究与实现.docx'
    doc.save(output_path)
    print('论文已生成:', output_path)
    import os
    print('完整路径:', os.path.abspath(output_path))
    return output_path

if __name__ == '__main__':
    main()
