// Bootstrap: inizializza l'estrattore di colori e l'animazione di
// espansione delle slide. Le classi vivono in color-extractor.js e
// slide-expander.js, caricati prima di questo file.
document.addEventListener('DOMContentLoaded', () => {
    new ColorExtractor();
    let settings = fetch("../data/settings.json").json()
    console.log(settings)
    const sections = document.querySelectorAll('.info-section');
    if (sections.length) {
        new SlideExpander(sections);
    }
});
