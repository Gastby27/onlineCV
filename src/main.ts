

document.addEventListener('DOMContentLoaded', () => {
    new ColorExtractor();
    

    const sections = document.querySelectorAll('.info-section');
    if (sections.length) {
        new SlideExpander(sections);
    }
});