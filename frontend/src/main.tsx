import "@fontsource-variable/anek-devanagari";
import "@fontsource-variable/hanken-grotesk";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { LanguageProvider } from "./i18n/useLanguage";
import { HomePage } from "./pages/HomePage";
import "./styles/index.css";

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <QueryClientProvider client={new QueryClient()}>
      <LanguageProvider>
        <HomePage />
      </LanguageProvider>
    </QueryClientProvider>
  </StrictMode>,
);
