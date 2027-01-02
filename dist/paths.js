// js/paths.js
const ROOT = new URL("../", document.currentScript.src); // project root
const fromRoot = (path) => new URL(path, ROOT).href;

const PATHS = {
  hardwareArchive: fromRoot("data/hardware_archive.json"),
  currentBuild: fromRoot("data/current_build.json"),
  settingsJson: fromRoot("data/settings.json"),
  agesJson: fromRoot("data/ages.json"),
  system: fromRoot("data/system.json"),
  personalInfos: fromRoot("data/personal_infos.json"),
  projects: fromRoot("data/projects.json")
  
};