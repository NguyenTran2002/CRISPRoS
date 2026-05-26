import { BrowserRouter, Route, Routes } from "react-router-dom";
import { ChatProvider } from "./contexts/ChatContext";
import DemoPage from "./pages/DemoPage";

export default function App() {
  return (
    <BrowserRouter>
      <ChatProvider>
        <Routes>
          <Route path="/" element={<DemoPage />} />
        </Routes>
      </ChatProvider>
    </BrowserRouter>
  );
}
