async function loadJson(path) {
    const res = await fetch(path);
    return res.json();
}