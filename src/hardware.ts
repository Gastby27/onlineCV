if (document.querySelector("#info-section")) {
    initHardwareArchive();
}

async function loadJson(path : string) {
    const res = await fetch(path);
    return res.json();
}

// async function populateDom(section_id) {

// }
async function initHardwareArchive() {
    const hardware = await loadJson("/data/hardware_archive.json");
    // const fragment = document.createDocumentFragment();
    
    for (const key in hardware.current_build) {
        const infoItem = document.getElementById("info-item");
        const infoValue = document.createElement('span');
        infoValue.className = "info-value";
        infoValue.textContent = hardware.current_build[key];
        
        if (infoItem) {
            infoItem.appendChild(infoValue)
        }
        // fragment.appendChild(infoCard)
    
    }
    // section.classList.add("loaded");
}