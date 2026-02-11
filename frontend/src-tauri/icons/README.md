# App icons

The app uses Tauri's default icon when `bundle.icon` is empty. To use custom icons:

```bash
npm run tauri icon path/to/your-1024x1024.png
```

Then add the generated paths to `tauri.conf.json` under `bundle.icon`.
