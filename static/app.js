let currentResumeText = "";
let isLoading = false;

document.addEventListener("DOMContentLoaded", () => {
  console.log("✅ AI求职助手 - 前端已加载");

  // 回车发送消息
  document.getElementById("user-input").addEventListener("keypress", function(e) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  });
});

async function uploadResume() {
  const fileInput = document.getElementById("resume-file");
  const status = document.getElementById("resume-status");
  const file = fileInput.files[0];

  if (!file) {
    alert("请选择简历文件");
    return;
  }

  // 检查文件格式
  const allowedTypes = ['application/pdf', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document', 'text/plain'];
  const allowedExtensions = ['.pdf', '.docx', '.txt'];
  const fileExt = file.name.slice(file.name.lastIndexOf('.')).toLowerCase();

  if (!allowedTypes.includes(file.type) && !allowedExtensions.includes(fileExt)) {
    alert("仅支持PDF、DOCX、TXT格式的简历文件");
    return;
  }

  status.textContent = "⌛ 正在解析简历...";
  const fd = new FormData();
  fd.append("file", file);

  try {
    const res = await fetch("/api/upload_resume", { method: "POST", body: fd });
    const data = await res.json();
    if (data.status === "success") {
      currentResumeText = data.resume_text;
      status.textContent = "✅ 解析成功";
      // 解析成功后可以提示用户可以生成JD了
      setTimeout(() => {
        status.textContent += " | 📝 可点击左下角按钮生成岗位JD";
      }, 1000);
    } else {
      status.textContent = "❌ 解析失败：" + data.msg;
    }
  } catch (e) {
    status.textContent = "❌ 请求失败：" + e.message;
  }
}

async function sendMessage() {
  const input = document.getElementById("user-input");
  const jd = document.getElementById("jd-input");
  const msg = input.value.trim();
  const chat = document.getElementById("chat-area");
  const sendBtn = document.querySelector(".send-btn");

  if (!msg || isLoading) return;

  // 添加用户消息
  chat.innerHTML += `<div class='user-msg'>${msg}</div>`;
  input.value = "";
  chat.scrollTop = chat.scrollHeight;

  // 设置加载状态
  isLoading = true;
  sendBtn.disabled = true;
  sendBtn.textContent = "AI思考中...";

  // 添加加载提示
  const loadingDiv = document.createElement("div");
  loadingDiv.className = "ai-msg loading";
  loadingDiv.textContent = "⌛ AI正在生成回复，请稍候...";
  chat.appendChild(loadingDiv);
  chat.scrollTop = chat.scrollHeight;

  try {
    const res = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        message: msg,
        resume_text: currentResumeText,
        jd_text: jd.value
      })
    });

    const data = await res.json();

    // 移除加载提示
    loadingDiv.remove();

    if (data.status === "success") {
      await typeWriter(data.reply);
    } else {
      chat.innerHTML += `<div class='ai-msg error'>${data.reply}</div>`;
    }

  } catch (e) {
    loadingDiv.remove();
    chat.innerHTML += `<div class='ai-msg error'>❌ 请求失败：${e.message}</div>`;
  } finally {
    // 恢复状态
    isLoading = false;
    sendBtn.disabled = false;
    sendBtn.textContent = "发送给 AI";
    chat.scrollTop = chat.scrollHeight;
  }
}

async function typeWriter(text) {
  const chat = document.getElementById("chat-area");
  const msgDiv = document.createElement("div");
  msgDiv.className = "ai-msg";
  chat.appendChild(msgDiv);

  // 逐字打印效果
  let displayText = "";
  for (let i = 0; i < text.length; i++) {
    displayText += text[i];
    msgDiv.textContent = displayText;
    chat.scrollTop = chat.scrollHeight;
    // 根据内容长度调整打字速度
    await new Promise(resolve => setTimeout(resolve, text.length > 500 ? 3 : 8));
  }
}

// 增强版：自动生成JD并填入输入框
async function autoGenerateJD() {
    if (!currentResumeText || currentResumeText.trim() === "") {
        alert("请先上传并解析简历");
        return;
    }

    const btn = document.getElementById("generateJdBtn");
    const originalText = btn.innerHTML;

    // 按钮加载状态
    btn.innerHTML = "⏳";
    btn.disabled = true;

    try {
        const res = await fetch("/api/generate_jd", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ resume_text: currentResumeText })
        });

        const data = await res.json();

        if (data.status === "success") {
            document.getElementById("jd-input").value = data.jd;
            // 在聊天区也显示生成的JD
            const chat = document.getElementById("chat-area");
            chat.innerHTML += `<div class='user-msg'>自动生成岗位JD</div>`;
            chat.innerHTML += `<div class='ai-msg'>✅ 已为您生成岗位JD并填入输入框：\n${data.jd}</div>`;
            chat.scrollTop = chat.scrollHeight;
            alert("✅ 已自动生成并填入岗位JD");
        } else {
            alert("❌ 生成失败：" + data.msg);
        }

    } catch (e) {
        alert("❌ 生成JD请求失败：" + e.message);
    } finally {
        // 恢复按钮状态
        btn.innerHTML = originalText;
        btn.disabled = false;
    }
}

async function autoGenerateJD() {
    if (!currentResumeText || currentResumeText.trim() === "") {
        alert("请先上传并解析简历！");
        return;
    }

    const btn = document.querySelector("#jd-input + button");
    btn.disabled = true;
    btn.textContent = "生成中...";

    try {
        const res = await fetch("/api/generate_jd", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ resume_text: currentResumeText })
        });
        const data = await res.json();

        if (data.status === "success") {
            // 自动填入文本框
            document.getElementById("jd-input").value = data.jd;
            alert("✅ 岗位JD已生成并自动填入！");
        } else {
            alert("❌ 生成失败：" + data.msg);
        }
    } catch (e) {
        alert("❌ 请求异常");
    } finally {
        btn.disabled = false;
        btn.textContent = "🎯 生成岗位JD";
    }
}