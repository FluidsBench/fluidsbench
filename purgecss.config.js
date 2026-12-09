module.exports = {
  content: ["_site/**/*.html", "_site/**/*.js"],
  css: ["_site/assets/css/*.css"],
  output: "_site/assets/css/",
  skippedContentGlobs: ["_site/assets/**/*.html"],
  // The leaderboard sets these attributes when it renders its rows and headers.
  dynamicAttributes: ["data-column-key", "data-column-group"],
};
