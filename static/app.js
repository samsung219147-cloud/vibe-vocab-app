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
    li.append(title, " ", del);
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
