module.exports = function override(config) {
  const webpack = require('webpack');

  config.resolve = config.resolve || {};
  config.resolve.fallback = {
    ...config.resolve.fallback,
    "child_process": false,
    "fs": false,
    "net": false,
    "tls": false,
    "dns": false,
    "url": false,
    "path": false,
    "os": false,
    "crypto": false,
    "stream": false,
    "http": false,
    "https": false,
    "zlib": false,
    "util": false,
    "buffer": false,
    "process": false,
  };

  config.plugins = config.plugins || [];
  config.plugins.push(
    new webpack.NormalModuleReplacementPlugin(/^node:/, (resource) => {
      resource.request = resource.request.replace(/^node:/, '');
    })
  );

  return config;
};
