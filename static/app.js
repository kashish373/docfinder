const $ = id => document.getElementById(id);

async function api(url, options) {
  const response = await fetch(url, options);
  if (response.status === 204) return null;
  const body = await response.json();
  if (!response.ok) throw new Error(typeof body.detail === "string" ? body.detail : "Request failed");
  return body;
}

// Document text is untrusted, so it is added as text nodes and never as HTML.
function highlight(element, text, question) {
  const words = new Set((question.toLowerCase().match(/[\p{L}\p{N}_]+/gu) || []).filter(w => w.length > 3));
  for (const part of text.split(/([\p{L}\p{N}_]+)/u)) {
    if (words.has(part.toLowerCase())) {
      const mark = document.createElement("mark");
      mark.textContent = part;
      element.append(mark);
    } else {
      element.append(part);
    }
  }
}

async function loadDocs() {
  const docs = await api("/api/documents");
  $("docs").replaceChildren(...docs.map(doc => {
    const item = document.createElement("li");
    const remove = document.createElement("button");
    remove.textContent = "Delete";
    remove.onclick = () => run(async () => { await api(`/api/documents/${doc.id}`, { method: "DELETE" }); await loadDocs(); });
    item.append(`${doc.name} (${doc.passages} passages) `, remove);
    return item;
  }));
}

async function run(action) {
  $("status").textContent = "";
  try { await action(); } catch (error) { $("status").textContent = error.message; }
}

$("upload").onsubmit = event => {
  event.preventDefault();
  run(async () => {
    const body = new FormData();
    body.append("file", $("file").files[0]);
    await api("/api/documents", { method: "POST", body });
    event.target.reset();
    await loadDocs();
  });
};

$("search").onsubmit = event => {
  event.preventDefault();
  run(async () => {
    const question = $("q").value;
    const results = await api("/api/search?q=" + encodeURIComponent(question));
    if (!results.length) $("status").textContent = "No matching passages.";
    $("results").replaceChildren(...results.map(result => {
      const article = document.createElement("article");
      const source = document.createElement("div");
      const text = document.createElement("div");
      source.className = "source";
      source.textContent = `${result.document}, passage ${result.passage}`;
      highlight(text, result.text, question);
      article.append(source, text);
      return article;
    }));
  });
};

run(loadDocs);
