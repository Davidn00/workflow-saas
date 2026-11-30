
import React from "react";
import ReactDOM from "react-dom/client";

function App() {
  return (
    <main>
      <h1>WorkFlow SaaS</h1>
      <p>Frontend foundation initialized.</p>
    </main>
  );
}

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
);
