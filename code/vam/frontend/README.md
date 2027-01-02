# VAM Frontend

## Overview

VAM frontend includes four applications, each part is a separate project and developed with Vue 3 + Typescript + Vite.
- [main](./main/README.md) - Main web application
- [pc-tool](./pc-tool/README.md) - Point cloud annotation tool
- [image-tool](./image-tool/README.md) - Image annotation tool
- [text-tool](./text-tool/README.md) - Text annotation tool

`shared/` holds the code that the applications have in common: the VAM API calls, the task lease, autosave, keyboard shortcuts, and the toolbar, frame strip, settings and review panels of the editors. It has no build of its own. Colors, contrast and keyboard rules are in [docs 12](../../../docs/04_Frontend_2D/12_UI_UX.md).

## Deploy

Each part is developed independently, and finally the static files are put together to `frontend/dist`.  

`main` build to `/main` -- nginx: `/`
`pc-tool` build to `/pc-tool` -- nginx: `/tool/pc`
`image-tool` build to `/image-tool` -- nginx: `/tool/image`
`text-tool` build to `/text-tool` -- nginx: `/tool/text`


## Related Information
- [vue](https://vuejs.org/)
- [vite](https://vitejs.dev/)
- [typescript](https://www.typescriptlang.org/)
- [vben admin](https://github.com/vbenjs/vue-vben-admin/)
