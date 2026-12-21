

if (document.querySelector("#current-build")) {
    await populateDom();
}


// async function populateDom(section_id) {

// }
async function initHardwareArchive() {
    const hardware = await loadJson("/data/hardware_archive.json");
    for (const key in hardware.current_build) {
        const infoItem = document.getElementsByClassName("info-item");
        console.log(infoItem)
        const infoValue = document.createElement("span");
        infoValue.id = "info-value";
        infoValue.textContent = hardware.current_build[key];
        
        if (infoItem) {
            infoItem.appendChild(infoValue)
        }
    }
}

function rainbowify(el) {
    const text = el.textContent;
    el.textContent = "";
    for (const [i, char] of [...text].entries()) {
        const span = document.createElement("span");
        span.textContent = char;
        span.style.color = `hsl(${(i / text.length) * 360}, 100%, 50%)`;
        el.appendChild(span);
    }
}

async function populateDom(){
    const hardware = await loadJson("/data/hardware_archive.json");
    const section = document.getElementById("current-build")
    const items = section.getElementsByClassName("info-item");
    for (const [i, [key, value]] of Object.entries(hardware.current_build).entries()) {
        const span = document.createElement("span");
        span.id = key;
        span.textContent = value;
        span.classList.add("rainbow")
        items[i].appendChild(span);
    }
}


