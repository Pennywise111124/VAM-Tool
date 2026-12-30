# VAM Frontend

## Overview

VAM frontend includes four applications, each part is a separate project and developed with Vue 3 + Typescript + Vite.
- [main](./main/README.md) - Main web application
- [pc-tool](./pc-tool/README.md) - Point cloud annotation tool
- [image-tool](./image-tool/README.md) - Image annotation tool
- [text-tool](./text-tool/README.md) - Text annotation tool

`shared/` holds the VAM API calls and the task lease used by these applications. It has no build of its own.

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
