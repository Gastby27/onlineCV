
async function entryPoint(){
    localStorage.setItem("age", "")
    const ages = await loadJson(PATHS.agesJson)
    const settings = await loadJson(PATHS.settingsJson);
    const system = await loadJson(PATHS.system)
    const currentBuild = await loadJson(PATHS.currentBuild);
    const personalInfos = await loadJson(PATHS.personalInfos);
    const projects = await loadJson(PATHS.projects)
    // await ageHandling(ages, settings);
    await populateCurrentBuild(currentBuild);
    await populateSystem(system);
    await populatePersonalInfos(personalInfos, ages, settings);
    const cards = await renderProjectCards(projects.length)
    await populateProjects(cards, projects);

}

async function populatePersonalInfos(infos, ages, settings) {
    const items = document.querySelectorAll(".info-grid .info-section#personal-infos .info-item .info-value");

    for (const [i, value] of Object.values(infos).entries()) {
        const item = items[i];
        if (!item) break;

        if (item.id === "age") {
            await ageHandling(ages, settings);
            continue;
        }

        typeText(item, String(value));
    }
}

async function populateSystem(system){
    const items = document.querySelectorAll(".info-grid .info-section#system .info-item .info-value");

    for (const [i, value] of Object.values(system).entries()) {
        const item = items[i];
        if (!item) break;


        typeText(item, String(value));
    }
}

async function populateCurrentBuild(hardware){
    const items = document.querySelectorAll("#current-build .info-item .info-value");
    const entries = Object.entries(hardware);

    for (const [i, [key, value]] of entries.entries()) {
        const item = items[i];
        if (!item) break;

        const component = item.id || key;
        const viewerUrl = `pages/component-3d.html?component=${encodeURIComponent(component)}`;
        item.classList.add("component-link");
        item.setAttribute("role", "button");
        item.setAttribute("tabindex", "0");
        item.onclick = () => openAnimatedViewport(item, viewerUrl);
        item.onkeydown = (event) => {
            if (event.key === "Enter" || event.key === " ") {
                event.preventDefault();
                openAnimatedViewport(item, viewerUrl);
            }
        };

        typeText(item, String(value));
    }
}


async function renderProjectCards(count) {
    const skeleton = document.querySelector(".project-card");
    const cards = Array.from({ length: count }, () => skeleton.cloneNode(true));

    skeleton.replaceWith(...cards);
    return cards;
}

async function populateProjects(cards, projects) {
    projects.forEach((project, i) => {
        cards[i].querySelector(".project-title").textContent = project["project-title"];
        cards[i].querySelector(".project-tech").textContent = project["project-tech"];
        cards[i].querySelector(".project-desc").textContent = project["project-description"];
    });
}

async function ageHandling(ages, settings) {
    const today = new Date();
    const birthday = new Date(settings.bday);

    let age = today.getFullYear() - birthday.getFullYear();

    const birthdayThisYear = new Date(
        today.getFullYear(),
        birthday.getMonth(),
        birthday.getDate()
    );

    if (today < birthdayThisYear) {
        age--;
    }

    typeText(document.getElementById("age"),
        String(ages[`${Math.floor(age / 10)}0`] + ages[age % 10]))
                
}

function typeText(el, text = el.textContent, delay = 50) {
    return new Promise((resolve) => {
        el.textContent = "";
        let i = 0;
        const timer = setInterval(() => {
            el.textContent += text[i++];
            if (i >= text.length) {
                clearInterval(timer);
                resolve();
            }
        }, delay);
    });
}

entryPoint();