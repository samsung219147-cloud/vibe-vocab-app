const $ = (id) => document.getElementById(id);

async function api(url, opts) {
  const r = await fetch(url, opts);
  const data = await r.json();
  if (!r.ok) throw new Error(data.error || "오류가 발생했습니다.");
  return data;
}

async function refresh() {
  const words = await api("/api/words");
  const ul = $("list");
  ul.innerHTML = "";
  for (const w of words) {
    const li = document.createElement("li");
    li.dataset.id = w.id;
    const title = document.createElement("b");
    title.textContent = w.word + " — " + w.meaning;
    const del = document.createElement("button");
    del.textContent = "삭제";
    del.className = "del";
    del.onclick = async () => { await api("/api/words/" + w.id, { method: "DELETE" }); refresh(); };
    const exBtn = document.createElement("button");
    exBtn.textContent = "예문 만들기";
    exBtn.className = "ex-btn";
    exBtn.onclick = async () => {
      exBtn.disabled = true;
      exBtn.textContent = "생성 중...";
      try { await api("/api/words/" + w.id + "/examples", { method: "POST" }); refresh(); }
      catch (err) { $("msg").textContent = err.message; exBtn.disabled = false; exBtn.textContent = "예문 만들기"; }
    };
    li.append(title, " ", exBtn, " ", del);
    for (const e of w.examples || []) {
      const ex = document.createElement("div");
      ex.className = "ex";
      ex.textContent = e.en + "\n" + e.ko;
      li.append(ex);
    }
    ul.append(li);
  }
}

$("form").onsubmit = async (e) => {
  e.preventDefault();
  $("msg").textContent = "";
  try {
    await api("/api/words", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ word: $("word").value, meaning: $("meaning").value }),
    });
    $("word").value = "";
    $("meaning").value = "";
    refresh();
  } catch (err) { $("msg").textContent = err.message; }
};

$("quiz-btn").onclick = async () => {
  const box = $("quiz");
  $("msg").textContent = "";
  box.textContent = "생성 중...";
  try {
    const quiz = await api("/api/quiz", { method: "POST" });
    box.innerHTML = "";
    quiz.forEach((q, i) => {
      const div = document.createElement("div");
      div.className = "q";
      const t = document.createElement("div");
      t.textContent = (i + 1) + ". " + q.question;
      const res = document.createElement("div");
      div.append(t);
      q.choices.forEach((c, idx) => {
        const b = document.createElement("button");
        b.textContent = c;
        b.className = "choice";
        b.onclick = () => {
          res.textContent = idx === Number(q.answer) ? "정답입니다!" : "오답 — 정답: " + q.choices[q.answer];
          res.className = idx === Number(q.answer) ? "" : "err";
        };
        div.append(b, " ");
      });
      div.append(res);
      box.append(div);
    });
  } catch (err) { box.textContent = ""; $("msg").textContent = err.message; }
};

refresh();
