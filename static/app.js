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
      exBtn.textContent = "만드는 중...";
      try { await api("/api/words/" + w.id + "/example", { method: "POST" }); refresh(); }
      catch (err) { $("msg").textContent = err.message; exBtn.disabled = false; exBtn.textContent = "예문 만들기"; }
    };
    li.append(title, " ", exBtn, " ", del);
    if (w.examples) {
      const ex = document.createElement("div");
      ex.className = "ex";
      ex.textContent = w.examples;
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

refresh();
