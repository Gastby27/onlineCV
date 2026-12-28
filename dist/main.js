// import { initHardwareArchive } from "./hardware.js";
// import {ColorExtractor} from "./color-extractor.js";

document.addEventListener('DOMContentLoaded', () => {
    // new ColorExtractor()
    
    
    // const favicon = document.getElementById('favicon');
    const moviesPosters = [];

    const sections = document.querySelectorAll('.info-section');
    if (sections.length) {
        // new SlideExpander(sections);
    }
})


async function entryPoint(){
    localStorage.setItem("age", "")
    const ages = await loadJson(PATHS.agesJson)
    const settings = await loadJson(PATHS.settingsJson);
    const system = await loadJson(PATHS.system)
    const currentBuild = await loadJson(PATHS.currentBuild);
    const personalInfos = await loadJson(PATHS.personalInfos)
    // await ageHandling(ages, settings)
    await populateCurrentBuild(currentBuild)
    await populateSystem(system)
    await populatePersonalInfos(personalInfos, ages, settings)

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

// async function ageHandling(ages, settings){
//     const age = localStorage.getItem("age");
//     if (!age){
//         console.log("executing")
//     }
//     const today = new Date()

//     console.log(today - settings.bday, age)
//     if ((today - settings.bday >= age) || !age){
//         localStorage.setItem("age", today - settings.bday);
//         const ageElement = document.getElementById("age");
//         ageElement.textContent = ages[age[0]+"0"] + ages[age[1]]
//         // console.log(ages[age[0]+"0"] + ages[age[1]])
//         // if (age.length() > 1){
//         // }
//     }
// }

// async function populateCurrentBuild(hardware){
//     const section = document.getElementById("current-build")
//     const items = section.getElementsByClassName("info-item");
//     for (const [i, [key, value]] of Object.entries(hardware.current_build).entries()) {
//         let span = document.getElementById(key);
//         span.textContent = value;
//         // span.classList.add("rainbow")
//     }
// }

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

async function populateCurrentBuild(hardware){
    // const section = document.getElementById("current-build")
    // const items = section.getElementsByClassName("info-item");
    // for (const [i, [key, value]] of Object.entries(hardware.current_build).entries()) {
    //     const item = document.createElement("div")
    //     item.className = "info-item"
        

    //     const infoLabel = document.createElement("span");
    //     const infoValue = document.createElement("span");
    //     infoLabel.className = "info-label"
    //     infoValue.className = "info-value"
    //     // infoLabel.textContent = key + ":"
    //     typeText(infoLabel, key + ":")
    //     // infoValue.textContent = value
    //     typeText(infoValue, value)
        
    //     infoValue.classList.add("rainbow")
    //     item.appendChild(infoLabel)
    //     item.appendChild(infoValue)
    //     section.appendChild(item)
    // }

    const items = document.querySelectorAll("#current-build .info-item .info-value");
    const entries = Object.entries(hardware);

    for (const [i, [key, value]] of entries.entries()) {
        const item = items[i];
        if (!item) break;

        // const infoLabel = document.createElement("span");
        // const infoValue = document.createElement("span");
        // infoLabel.className = "info-label";
        // infoValue.className = "info-value";

        // typeText(infoLabel, key + ":");
        typeText(item, String(value));
    }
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

entryPoint();