const base = "https://cdn.jsdelivr.net/pyodide/v0.27.7/full/";
let runtime;

async function initialize() {
  importScripts(base + "pyodide.js");
  const [py, source] = await Promise.all([
    loadPyodide({indexURL: base}),
    fetch("./egov_to_markdown.py", {cache: "no-cache"})
  ]);
  if (!source.ok) throw new Error("Python file missing");
  py.FS.writeFile("egov_to_markdown.py", await source.text());
  py.runPython("import egov_to_markdown as law");
  return py;
}

self.onmessage = async ({data: url}) => {
  let message = "変換環境を読み込めませんでした。通信環境を確認して再試行してください。";
  let py;
  try {
    if (!runtime) {
      postMessage({status: "Python（WebAssembly）を読み込んでいます…"});
      runtime = await initialize();
    }
    py = runtime;
    message = "法令IDまでのURLを入力してください。時点指定などのクエリは使用できません。";
    py.globals.set("url", url);
    const api = py.runPython("law.law_api_url(law.parse_law_id(url))");
    postMessage({status: "e-Gov から法令を取得しています…"});
    message = "e-Gov に接続できませんでした。時間をおいて再試行してください。";
    const response = await fetch(api, {signal: AbortSignal.timeout(60000)});
    if (!response.ok) {
      postMessage({error: [400,404].includes(response.status)
        ? "法令が見つかりません。URLを確認してください。"
        : "e-Gov から取得できませんでした（HTTP " + response.status + "）。再試行してください。"});
      return;
    }
    const xml = await response.text();
    postMessage({status: "Markdown に変換しています…"});
    message = "法令本文を読み取れませんでした。法令ページのURLを確認してください。";
    py.globals.set("xml", xml);
    const result = py.runPython("law.render_law(law.parse_law_id(url), xml)");
    try {
      const [filename, markdown] = result.toJs();
      postMessage({filename, markdown});
    } finally {
      result.destroy();
    }
  } catch (error) {
    console.error(error);
    postMessage({error: message});
  } finally {
    py?.globals.delete("xml");
  }
};
