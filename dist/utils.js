
const DATA_PATH = "../data";
const SETTINGS_PATH = DATA_PATH + "/" + "settings.json"
const AGES_PATH = DATA_PATH + "/" + "ages.json";
const HARDWARE_PATH = DATA_PATH + "/" + "hardware_archive.json"



async function loadJson(path) {
    const res = await fetch(path);
    return res.json();
}