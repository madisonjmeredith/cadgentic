export default {
  multipass: true,
  plugins: [
    {
      name: 'preset-default',
      params: {
        overrides: {
          cleanupIds: false, // sprites, CSS, and aria-labelledby reference these IDs from outside the file
          removeHiddenElems: false, // deletes every <symbol> the file doesn't use itself, emptying sprites
          removeUnknownsAndDefaults: { keepRoleAttr: true },
        },
      },
    },
  ],
};
