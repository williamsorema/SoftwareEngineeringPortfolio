import { BrowserRouter as Router, Routes, Route, Outlet } from "react-router-dom";
import { AuthProvider } from "./context/AuthContext";
import { OnboardingProvider } from "./context/OnboardingContext";
import { ChatProvider } from "./context/ChatContext";
import ProtectedRoute from "./components/routing/ProtectedRoute";

import PagesURL from "./router/routes";
import Landing from "./pages/LandingPage/LandingPage";
import RegisterPage from "./pages/authentication/RegisterPage/RegisterPage";
import ProfileSetupPage from "./pages/authentication/ProfileSetupPage/ProfileSetupPage";
import SelfAssessmentIntroPage from "./pages/SelfAssessmentIntroPage/SelfAssessmentIntroPage";
import SelectDevicesPage from "./pages/SelectDevicesPage/SelectDevicesPage";
import ProfileCreationConfirmation from "./pages/ProfileCreationConfirmation/ProfileCreationConfirmation";
import SelfAssessmentQuestionsPage from './pages/SelfAssessmentQuestionsPage/SelfAssessmentQuestionsPage';
import ChatPage from "./pages/ChatPage/ChatPage";
import ProfilePage from "./pages/ProfilePage/ProfilePage";

function App() {
    return (
        <AuthProvider>
            <Router>
                <Routes>
                    {/* Landing Page: Login/Signup Page */}
                    <Route path={PagesURL.landing} element={<Landing />} />

                    {/* Onboarding Process: Profile Creation */}
                    <Route element={<OnboardingProvider><Outlet /></OnboardingProvider>}>
                        <Route path={PagesURL.register} element={<RegisterPage />} />
                        <Route path={PagesURL.profileSetup} element={<ProfileSetupPage />} />
                        <Route path={PagesURL.selectDevices} element={<SelectDevicesPage />} />
                        <Route path={PagesURL.selfAssessmentIntro} element={<SelfAssessmentIntroPage />} />
                        <Route path={PagesURL.selfAssessmentQuestions} element={<SelfAssessmentQuestionsPage />} />
                        <Route path={PagesURL.profileConfirmation} element={<ProfileCreationConfirmation />} />
                    </Route>

                    {/* Chat Page: Chat With AskPolaris AI */}
                    <Route
                        path={PagesURL.chat}
                        element={
                            <ProtectedRoute>
                                <ChatProvider>
                                    <ChatPage />
                                </ChatProvider>
                            </ProtectedRoute>
                        }
                    />

                    {/* Profile Page: User Profile */}
                    <Route
                        path={PagesURL.profile}
                        element={
                            <ProtectedRoute>
                                <ChatProvider>
                                    <ProfilePage />
                                </ChatProvider>
                            </ProtectedRoute>
                        }
                    />
                </Routes>
            </Router>
        </AuthProvider>
    );
}

export default App;