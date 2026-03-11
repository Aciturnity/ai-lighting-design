// vite.config.ts
import { defineConfig } from "file:///C:/Users/lml/Desktop/%E9%A1%B9%E7%9B%AE%E6%B1%87%E6%80%BB/AI%E5%86%85%E5%AE%B9%E7%94%9F%E6%88%90%E5%B9%B3%E5%8F%B0/ai_note_generate-master%20(1)/ai_note_generate-master/frontend/node_modules/vite/dist/node/index.js";
import vue from "file:///C:/Users/lml/Desktop/%E9%A1%B9%E7%9B%AE%E6%B1%87%E6%80%BB/AI%E5%86%85%E5%AE%B9%E7%94%9F%E6%88%90%E5%B9%B3%E5%8F%B0/ai_note_generate-master%20(1)/ai_note_generate-master/frontend/node_modules/@vitejs/plugin-vue/dist/index.mjs";
import { resolve } from "path";
import AutoImport from "file:///C:/Users/lml/Desktop/%E9%A1%B9%E7%9B%AE%E6%B1%87%E6%80%BB/AI%E5%86%85%E5%AE%B9%E7%94%9F%E6%88%90%E5%B9%B3%E5%8F%B0/ai_note_generate-master%20(1)/ai_note_generate-master/frontend/node_modules/unplugin-auto-import/dist/vite.js";
import Components from "file:///C:/Users/lml/Desktop/%E9%A1%B9%E7%9B%AE%E6%B1%87%E6%80%BB/AI%E5%86%85%E5%AE%B9%E7%94%9F%E6%88%90%E5%B9%B3%E5%8F%B0/ai_note_generate-master%20(1)/ai_note_generate-master/frontend/node_modules/unplugin-vue-components/dist/vite.mjs";
import { ElementPlusResolver } from "file:///C:/Users/lml/Desktop/%E9%A1%B9%E7%9B%AE%E6%B1%87%E6%80%BB/AI%E5%86%85%E5%AE%B9%E7%94%9F%E6%88%90%E5%B9%B3%E5%8F%B0/ai_note_generate-master%20(1)/ai_note_generate-master/frontend/node_modules/unplugin-vue-components/dist/resolvers.mjs";
var __vite_injected_original_dirname = "C:\\Users\\lml\\Desktop\\\u9879\u76EE\u6C47\u603B\\AI\u5185\u5BB9\u751F\u6210\u5E73\u53F0\\ai_note_generate-master (1)\\ai_note_generate-master\\frontend";
var vite_config_default = defineConfig({
  plugins: [
    vue(),
    AutoImport({
      resolvers: [ElementPlusResolver()],
      imports: ["vue", "vue-router", "pinia"],
      dts: true
    }),
    Components({
      resolvers: [ElementPlusResolver()],
      dts: true
    })
  ],
  resolve: {
    alias: {
      "@": resolve(__vite_injected_original_dirname, "src")
    }
  },
  server: {
    port: 5173,
    host: true,
    proxy: {
      "/api": {
        target: "http://localhost:8000",
        // target: 'http://note.37wuxian.com',
        changeOrigin: true,
        secure: false
      }
    }
  },
  define: {
    __VUE_OPTIONS_API__: true,
    // 必须为 true
    __VUE_PROD_DEVTOOLS__: false
    // 生产环境禁用
  },
  strictPort: true
});
export {
  vite_config_default as default
};
//# sourceMappingURL=data:application/json;base64,ewogICJ2ZXJzaW9uIjogMywKICAic291cmNlcyI6IFsidml0ZS5jb25maWcudHMiXSwKICAic291cmNlc0NvbnRlbnQiOiBbImNvbnN0IF9fdml0ZV9pbmplY3RlZF9vcmlnaW5hbF9kaXJuYW1lID0gXCJDOlxcXFxVc2Vyc1xcXFxsbWxcXFxcRGVza3RvcFxcXFxcdTk4NzlcdTc2RUVcdTZDNDdcdTYwM0JcXFxcQUlcdTUxODVcdTVCQjlcdTc1MUZcdTYyMTBcdTVFNzNcdTUzRjBcXFxcYWlfbm90ZV9nZW5lcmF0ZS1tYXN0ZXIgKDEpXFxcXGFpX25vdGVfZ2VuZXJhdGUtbWFzdGVyXFxcXGZyb250ZW5kXCI7Y29uc3QgX192aXRlX2luamVjdGVkX29yaWdpbmFsX2ZpbGVuYW1lID0gXCJDOlxcXFxVc2Vyc1xcXFxsbWxcXFxcRGVza3RvcFxcXFxcdTk4NzlcdTc2RUVcdTZDNDdcdTYwM0JcXFxcQUlcdTUxODVcdTVCQjlcdTc1MUZcdTYyMTBcdTVFNzNcdTUzRjBcXFxcYWlfbm90ZV9nZW5lcmF0ZS1tYXN0ZXIgKDEpXFxcXGFpX25vdGVfZ2VuZXJhdGUtbWFzdGVyXFxcXGZyb250ZW5kXFxcXHZpdGUuY29uZmlnLnRzXCI7Y29uc3QgX192aXRlX2luamVjdGVkX29yaWdpbmFsX2ltcG9ydF9tZXRhX3VybCA9IFwiZmlsZTovLy9DOi9Vc2Vycy9sbWwvRGVza3RvcC8lRTklQTElQjklRTclOUIlQUUlRTYlQjElODclRTYlODAlQkIvQUklRTUlODYlODUlRTUlQUUlQjklRTclOTQlOUYlRTYlODglOTAlRTUlQjklQjMlRTUlOEYlQjAvYWlfbm90ZV9nZW5lcmF0ZS1tYXN0ZXIlMjAoMSkvYWlfbm90ZV9nZW5lcmF0ZS1tYXN0ZXIvZnJvbnRlbmQvdml0ZS5jb25maWcudHNcIjtpbXBvcnQgeyBkZWZpbmVDb25maWcgfSBmcm9tICd2aXRlJ1xuaW1wb3J0IHZ1ZSBmcm9tICdAdml0ZWpzL3BsdWdpbi12dWUnXG5pbXBvcnQgeyByZXNvbHZlIH0gZnJvbSAncGF0aCdcbmltcG9ydCBBdXRvSW1wb3J0IGZyb20gJ3VucGx1Z2luLWF1dG8taW1wb3J0L3ZpdGUnXG5pbXBvcnQgQ29tcG9uZW50cyBmcm9tICd1bnBsdWdpbi12dWUtY29tcG9uZW50cy92aXRlJ1xuaW1wb3J0IHsgRWxlbWVudFBsdXNSZXNvbHZlciB9IGZyb20gJ3VucGx1Z2luLXZ1ZS1jb21wb25lbnRzL3Jlc29sdmVycydcblxuLy8gaHR0cHM6Ly92aXRlanMuZGV2L2NvbmZpZy9cbmV4cG9ydCBkZWZhdWx0IGRlZmluZUNvbmZpZyh7XG4gIHBsdWdpbnM6IFtcbiAgICB2dWUoKSxcbiAgICBBdXRvSW1wb3J0KHtcbiAgICAgIHJlc29sdmVyczogW0VsZW1lbnRQbHVzUmVzb2x2ZXIoKV0sXG4gICAgICBpbXBvcnRzOiBbJ3Z1ZScsICd2dWUtcm91dGVyJywgJ3BpbmlhJ10sXG4gICAgICBkdHM6IHRydWUsXG4gICAgfSksXG4gICAgQ29tcG9uZW50cyh7XG4gICAgICByZXNvbHZlcnM6IFtFbGVtZW50UGx1c1Jlc29sdmVyKCldLFxuICAgICAgZHRzOiB0cnVlLFxuICAgIH0pLFxuICBdLFxuICByZXNvbHZlOiB7XG4gICAgYWxpYXM6IHtcbiAgICAgICdAJzogcmVzb2x2ZShfX2Rpcm5hbWUsICdzcmMnKSxcbiAgICB9LFxuICB9LFxuICBzZXJ2ZXI6IHtcbiAgICBwb3J0OiA1MTczLFxuICAgIGhvc3Q6IHRydWUsXG4gICAgcHJveHk6IHtcbiAgICAgICcvYXBpJzoge1xuICAgICAgICB0YXJnZXQ6ICdodHRwOi8vbG9jYWxob3N0OjgwMDAnLFxuICAgICAgICAvLyB0YXJnZXQ6ICdodHRwOi8vbm90ZS4zN3d1eGlhbi5jb20nLFxuICAgICAgICBjaGFuZ2VPcmlnaW46IHRydWUsXG4gICAgICAgIHNlY3VyZTogZmFsc2UsXG4gICAgICB9LFxuICAgIH0sXG4gIH0sXG4gICAgZGVmaW5lOiB7XG4gICAgX19WVUVfT1BUSU9OU19BUElfXzogdHJ1ZSwgICAgLy8gXHU1RkM1XHU5ODdCXHU0RTNBIHRydWVcbiAgICBfX1ZVRV9QUk9EX0RFVlRPT0xTX186IGZhbHNlICAvLyBcdTc1MUZcdTRFQTdcdTczQUZcdTU4ODNcdTc5ODFcdTc1MjhcbiAgfSxcbiAgc3RyaWN0UG9ydDogdHJ1ZVxufSkiXSwKICAibWFwcGluZ3MiOiAiO0FBQW1qQixTQUFTLG9CQUFvQjtBQUNobEIsT0FBTyxTQUFTO0FBQ2hCLFNBQVMsZUFBZTtBQUN4QixPQUFPLGdCQUFnQjtBQUN2QixPQUFPLGdCQUFnQjtBQUN2QixTQUFTLDJCQUEyQjtBQUxwQyxJQUFNLG1DQUFtQztBQVF6QyxJQUFPLHNCQUFRLGFBQWE7QUFBQSxFQUMxQixTQUFTO0FBQUEsSUFDUCxJQUFJO0FBQUEsSUFDSixXQUFXO0FBQUEsTUFDVCxXQUFXLENBQUMsb0JBQW9CLENBQUM7QUFBQSxNQUNqQyxTQUFTLENBQUMsT0FBTyxjQUFjLE9BQU87QUFBQSxNQUN0QyxLQUFLO0FBQUEsSUFDUCxDQUFDO0FBQUEsSUFDRCxXQUFXO0FBQUEsTUFDVCxXQUFXLENBQUMsb0JBQW9CLENBQUM7QUFBQSxNQUNqQyxLQUFLO0FBQUEsSUFDUCxDQUFDO0FBQUEsRUFDSDtBQUFBLEVBQ0EsU0FBUztBQUFBLElBQ1AsT0FBTztBQUFBLE1BQ0wsS0FBSyxRQUFRLGtDQUFXLEtBQUs7QUFBQSxJQUMvQjtBQUFBLEVBQ0Y7QUFBQSxFQUNBLFFBQVE7QUFBQSxJQUNOLE1BQU07QUFBQSxJQUNOLE1BQU07QUFBQSxJQUNOLE9BQU87QUFBQSxNQUNMLFFBQVE7QUFBQSxRQUNOLFFBQVE7QUFBQTtBQUFBLFFBRVIsY0FBYztBQUFBLFFBQ2QsUUFBUTtBQUFBLE1BQ1Y7QUFBQSxJQUNGO0FBQUEsRUFDRjtBQUFBLEVBQ0UsUUFBUTtBQUFBLElBQ1IscUJBQXFCO0FBQUE7QUFBQSxJQUNyQix1QkFBdUI7QUFBQTtBQUFBLEVBQ3pCO0FBQUEsRUFDQSxZQUFZO0FBQ2QsQ0FBQzsiLAogICJuYW1lcyI6IFtdCn0K
