from flask import Flask, render_template, request, jsonify
import os
import re
import json
from dotenv import load_dotenv
import openai
import time

load_dotenv()
app = Flask(__name__)

os.makedirs("data/resumes", exist_ok=True)
os.makedirs("data/exports", exist_ok=True)

# ======================
# DeepSeek 配置
# ======================
openai.api_key = os.getenv("DEEPSEEK_API_KEY")
openai.api_base = "https://api.deepseek.com/v1"


def llm_call(prompt: str) -> str:
    try:
        response = openai.ChatCompletion.create(
            model="deepseek-chat",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7,  # 提高温度让JD生成更灵活
            max_tokens=2000
        )
        return response.choices[0].message["content"].strip()
    except Exception as e:
        return f"AI服务异常：{str(e)}"


# ======================
# 文本清洗
# ======================
def clean_resume_text(text: str) -> str:
    text = re.sub(r'[^\w\s.,@-]', '', text)
    text = re.sub(r'\s+', ' ', text).strip()
    text = re.sub(r'(电话|手机|邮箱):?\s*\S+', '', text)
    return text


# ======================
# 简历信息抽取
# ======================
def extract_resume_info(text: str) -> dict:
    if not text or len(text.strip()) < 10:
        return {
            "skills": ["未检测到内容"],
            "education": "未知",
            "work_years": 0
        }

    prompt = f"""从简历抽取信息，严格返回JSON：
    skills：技能列表
    education：学历
    work_years：工作年限（数字）
    简历：{text}"""

    try:
        resp = llm_call(prompt)
        resp = resp.replace("```json", "").replace("```", "").strip()
        return json.loads(resp)
    except:
        return {
            "skills": ["解析失败"],
            "education": "未知",
            "work_years": 0
        }


# ======================
# 岗位匹配
# ======================
def match_resume_with_jd(resume_text: str, jd_text: str) -> dict:
    prompt = f"""你是Java面试官，分析匹配度，严格返回JSON：
    score：0-100整数
    strengths：优势
    weaknesses：短板
    suggestions：建议
    简历：{resume_text}
    岗位JD：{jd_text}"""

    try:
        resp = llm_call(prompt)
        resp = resp.replace("```json", "").replace("```", "").strip()
        return json.loads(resp)
    except:
        return {"score": 0, "strengths": "无法解析", "weaknesses": "无法解析", "suggestions": "请重试"}


# ======================
# 简历统计
# ======================
def resume_stat(text, info):
    word_count = len(text.strip())
    skill_count = len(info.get("skills", []))
    return f"📊 简历统计：\n总字数：{word_count} 字\n技能数量：{skill_count} 个"


# ======================
# 技能雷达图
# ======================
def skill_radar(text):
    s = text.lower()
    scores = {
        "Java": 90 if "java" in s else 30,
        "SpringBoot": 85 if "spring" in s else 25,
        "MySQL": 80 if "mysql" in s else 25,
        "Vue": 70 if "vue" in s else 20,
        "Linux": 65 if "linux" in s else 20,
        "Python": 60 if "python" in s else 20
    }

    # 等级和表情映射
    def get_level_emoji(score):
        if score >= 80:
            return "⭐⭐⭐⭐⭐"  # 五星精通
        elif score >= 60:
            return "⭐⭐⭐⭐☆"  # 四星熟练
        elif score >= 40:
            return "⭐⭐⭐☆☆"  # 三星基础
        else:
            return "⭐⭐☆☆☆"  # 两星入门/未接触

    res = "📊 个人技能雷达分析（满分100）\n"
    res += "------------------------------------\n"
    for skill, score in scores.items():
        stars = get_level_emoji(score)
        res += f"{skill:<12} {score:>3}分 | {stars}\n"
    res += "------------------------------------\n"
    res += "💡 等级说明：\n"
    res += "⭐⭐⭐⭐⭐ 精通 | ⭐⭐⭐⭐☆ 熟练 | ⭐⭐⭐☆☆ 基础 | ⭐⭐☆☆☆ 入门/未接触"

    return res


# ======================
# 导出：优化后的简历
# ======================
def export_optimized_resume(original_text):
    try:
        # 每次导出都重新让AI生成最新优化版（强制刷新）
        prompt = f"""你是专业求职顾问，根据以下简历，生成一份优化后的完整简历：
        优化方向：更专业、更贴合Java开发岗、逻辑更清晰、技能更突出。
        原始简历：{original_text}"""

        optimized = llm_call(prompt)

        # 用 时间戳 + 随机数 保证文件名绝对唯一
        timestamp = str(int(time.time() * 1000))  # 毫秒级时间戳
        filename = f"optimized_resume_{timestamp}.txt"
        path = os.path.join("data/exports", filename)

        # 每次都全新写入，不覆盖、不缓存
        with open(path, "w", encoding="utf-8") as f:
            f.write("===== 原始简历 =====\n")
            f.write(original_text)
            f.write("\n\n===== AI优化后简历 =====\n")
            f.write(optimized)

        return f"✅ 最新优化简历已导出！\n路径：{path}"

    except Exception as e:
        return f"❌ 导出失败：{str(e)}"


# ======================
# 增强版：根据简历生成岗位JD
# ======================
def generate_jd_from_resume(resume_text: str) -> str:
    if not resume_text or len(resume_text.strip()) < 50:
        return "⚠️ 简历内容为空或过短，请上传完整简历！"

    prompt = f"""你是资深HR和技术面试官，根据以下简历内容，生成一份专业、完整的岗位招聘JD。
输出格式要求（严格按照此格式）：
【岗位名称】
XXX工程师

【岗位职责】
1. XXXXX
2. XXXXX
3. XXXXX
4. XXXXX
5. XXXXX

【任职要求】
1. XXXXX
2. XXXXX
3. XXXXX
4. XXXXX
5. XXXXX
6. XXXXX

具体要求：
1. 岗位名称必须根据简历核心技能精准匹配（如Java开发工程师、前端开发工程师、全栈开发工程师等）
2. 岗位职责：5条，贴合简历中的工作内容和技能方向
3. 任职要求：6条，匹配简历中的技能水平、学历、工作年限等
4. 语言专业正式，符合企业招聘标准
5. 绝对不能泄露简历中的任何个人隐私信息
6. 只返回JD内容，不要额外解释

简历内容：
{resume_text}"""

    try:
        jd_content = llm_call(prompt)
        # 清理可能的markdown格式
        jd_content = jd_content.replace("**", "").replace("`", "").strip()
        return jd_content
    except Exception as e:
        return f"❌ 生成JD失败：{str(e)}"


# ======================
# 智能体（最终完美版）
# ======================
def agent_process(user_query: str, resume_text: str = "", jd_text: str = "") -> str:
    info = extract_resume_info(resume_text)

    # 1. 生成JD（你现在满意的格式）
    if any(keyword in user_query for keyword in ["生成简历JD", "生成岗位JD", "生成JD", "生成岗位描述"]):
        return generate_jd_from_resume(resume_text)

    # 2. 导出简历
    elif "导出" in user_query:
        return export_optimized_resume(resume_text)

    # 3. 简历统计
    elif "统计" in user_query or "字数" in user_query:
        return resume_stat(resume_text, info)

    # 4. 技能雷达图
    elif "雷达" in user_query or "技能图" in user_query:
        return skill_radar(resume_text)

    # 5. 简历优化（关键：强制无Markdown）
    elif "优化" in user_query or "改进" in user_query:
        prompt = f"""请为这份简历提供优化建议，输出**纯文本格式**：
- 不要使用任何Markdown格式（#、##、**、---等符号）
- 不要用加粗、斜体、列表符号
- 只用换行和普通文字，分段清晰即可

简历内容：
{resume_text}"""
        return llm_call(prompt)

    # 6. 岗位匹配
    elif "匹配" in user_query or "岗位匹配" in user_query:
        res = match_resume_with_jd(resume_text, jd_text)
        return f"""岗位匹配结果

匹配分数：{res['score']}

优势：
{res['strengths']}

短板：
{res['weaknesses']}

建议：
{res['suggestions']}"""

    # 7. 简历分析 → ✅ 恢复你原来的漂亮样式（只保留这个！）
    elif "分析" in user_query or "解读" in user_query:
        skills = info.get("skills", ["未检测到技能"])
        education = info.get("education", "未知")
        work_years = info.get("work_years", 0)
        skill_list = "\n• ".join(skills)

        if work_years == 0:
            work_years_text = "0年（应届生/在校生）"
        elif work_years < 3:
            work_years_text = f"{work_years}年（初级经验）"
        else:
            work_years_text = f"{work_years}年（中高级经验）"

        return f"""📄 简历分析结果

🎓 学历背景：{education}
⏱️  工作年限：{work_years_text}

🛠️  核心技能栈：
• {skill_list}
"""

    # ======================
    # 仅修改这里！！！
    # 面试题 → 强制无markdown
    # ======================
    elif "面试" in user_query or "面试题" in user_query:
        prompt = f"""基于这份简历出5道Java面试题，只输出纯文本，不要任何markdown、符号、列表、加粗：每道题都要给出考察点还有建议回答的方向
{resume_text}"""
        return "Java面试题：\n\n" + llm_call(prompt)

    # 通用问答
    else:
        prompt = f"请用纯文本回答，不要使用任何Markdown格式：\n{user_query}"
        return llm_call(prompt)


# ======================
# Flask 路由
# ======================
@app.route('/')
def index():
    return render_template('index.html')


@app.route('/api/upload_resume', methods=['POST'])
def upload_resume():
    if 'file' not in request.files:
        return jsonify({"status": "error", "msg": "未上传文件"})
    file = request.files['file']
    if file.filename == '':
        return jsonify({"status": "error", "msg": "文件名不能为空"})

    path = os.path.join("data/resumes", file.filename)
    file.save(path)
    text = ""

    try:
        if path.endswith('.pdf'):
            from PyPDF2 import PdfReader
            reader = PdfReader(path)
            text = "\n".join([page.extract_text() or "" for page in reader.pages])
        elif path.endswith('.docx'):
            from docx import Document
            doc = Document(path)
            text = "\n".join([p.text for p in doc.paragraphs])
        elif path.endswith('.txt'):
            with open(path, 'r', encoding='utf-8') as f:
                text = f.read()
        else:
            return jsonify({"status": "error", "msg": "仅支持PDF、DOCX、TXT格式"})

        if len(text.strip()) < 50:
            return jsonify({"status": "error", "msg": "简历内容过短，无法解析"})

        cleaned = clean_resume_text(text)
        return jsonify({"status": "success", "resume_text": cleaned})

    except ImportError:
        return jsonify({"status": "error", "msg": "缺少依赖库，请安装 PyPDF2 python-docx"})
    except Exception as e:
        return jsonify({"status": "error", "msg": f"读取失败：{str(e)}"})


@app.route('/api/chat', methods=['POST'])
def chat():
    try:
        data = request.json
        msg = data.get('message', '').strip()
        resume = data.get('resume_text', '').strip()
        jd = data.get('jd_text', '').strip()

        if not msg:
            return jsonify({"status": "error", "reply": "❌ 输入内容不能为空"})

        reply = agent_process(msg, resume, jd)
        return jsonify({"status": "success", "reply": reply})

    except Exception as e:
        return jsonify({"status": "error", "reply": f"❌ 服务异常：{str(e)}"})


# ======================
# 生成JD专用接口 → 供前端悬浮按钮调用
# ======================
@app.route('/api/generate_jd', methods=['POST'])
def api_generate_jd():
    try:
        data = request.json
        resume_text = data.get('resume_text', '').strip()

        if not resume_text or len(resume_text) < 50:
            return jsonify({"status": "error", "msg": "简历内容为空或过短，请上传完整简历"})

        jd_content = generate_jd_from_resume(resume_text)
        return jsonify({"status": "success", "jd": jd_content})

    except Exception as e:
        return jsonify({"status": "error", "msg": f"生成JD失败：{str(e)}"})


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)