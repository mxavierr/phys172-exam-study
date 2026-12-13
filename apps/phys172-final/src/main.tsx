import "@fontsource/host-grotesk/300.css";
import "@fontsource/host-grotesk/400.css";
import "@fontsource/host-grotesk/500.css";
import "@fontsource/host-grotesk/600.css";
import "@fontsource/host-grotesk/700.css";
import "@fontsource/ibm-plex-mono/400.css";
import "@fontsource/ibm-plex-mono/500.css";
import "@fontsource/stix-two-text/400.css";
import "@fontsource/stix-two-text/400-italic.css";
import "@fontsource/stix-two-text/600.css";
import "katex/dist/katex.min.css";
import "./styles.css";

import { createRoot } from "react-dom/client";
import { useEffect, useState } from "react";
import App from "./App";
import Mock from "./Mock";
import { Welcome } from "./Welcome";

function Root() {
  const [mock, setMock] = useState(() => location.hash === "#mock");
  useEffect(() => {
    let saved: string | null = null;
    try { saved = localStorage.getItem("phys172-final:theme"); } catch { /* storage blocked */ }
    if (!document.documentElement.dataset.theme) {
      document.documentElement.dataset.theme =
        saved ?? (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
    }
    const sync = () => setMock(location.hash === "#mock");
    window.addEventListener("hashchange", sync);
    return () => window.removeEventListener("hashchange", sync);
  }, []);
  return <>
    <Welcome />
    <nav className="site-nav" aria-label="BoilerCram">
      <a href="../../">BoilerCram</a><span aria-hidden="true">/</span>
      <a href="../">PHYS 172</a><span aria-hidden="true">/</span>
      <a href="./" aria-current="page">Final Exam</a>
    </nav>
    {mock
      ? <Mock onExit={() => { location.hash = ""; }} />
      : <App navigation={<a className="btn secondary" href="#mock" title="30 questions, 2 hours">Mock final</a>} />}
  </>;
}

createRoot(document.getElementById("root")!).render(<Root />);
