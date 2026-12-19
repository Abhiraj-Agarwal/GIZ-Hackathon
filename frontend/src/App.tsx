import { lazy, Suspense } from "react";
import { BrowserRouter, Route, Routes } from "react-router-dom";
import { Shell } from "./components/Shell";
import { Loading } from "./components/ui";
import Overview from "./pages/Overview";

const Tips = lazy(() => import("./pages/Tips"));
const Uncertainty = lazy(() => import("./pages/Uncertainty"));
const Validation = lazy(() => import("./pages/Validation"));
const Transparency = lazy(() => import("./pages/Transparency"));
const Upload = lazy(() => import("./pages/Upload"));

export default function App() {
  return (
    <BrowserRouter basename="/app">
      <Shell>
        <Suspense fallback={<Loading />}>
          <Routes>
            <Route path="/" element={<Overview />} />
            <Route path="/tips" element={<Tips />} />
            <Route path="/uncertainty" element={<Uncertainty />} />
            <Route path="/validation" element={<Validation />} />
            <Route path="/transparency" element={<Transparency />} />
            <Route path="/upload" element={<Upload />} />
            <Route path="*" element={<Overview />} />
          </Routes>
        </Suspense>
      </Shell>
    </BrowserRouter>
  );
}
