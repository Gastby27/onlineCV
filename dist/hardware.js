

if (document.querySelector("#current-build")) {
    await populateDom();
}


// async function populateDom(section_id) {

// }
async function initHardwareArchive() {
    const currentBuild = await loadJson(PATHS.currentBuild);
    for (const key in currentBuild) {
        const infoItem = document.getElementsByClassName("info-item");
        console.log(infoItem)
        const infoValue = document.createElement("span");
        infoValue.id = "info-value";
        infoValue.textContent = currentBuild[key];
        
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
    const currentBuild = await loadJson(PATHS.currentBuild);
    const section = document.getElementById("current-build")
    const items = section.getElementsByClassName("info-item");
    for (const [i, [key, value]] of Object.entries(currentBuild).entries()) {
        const span = document.createElement("span");
        span.id = key;
        span.textContent = value;
        span.classList.add("rainbow")
        items[i].appendChild(span);
    }
}


