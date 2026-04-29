// components/OnboardingWrapper.tsx
import { Outlet } from "react-router-dom";
import { OnboardingProvider } from "../../context/OnboardingContext";

export default function OnboardingWrapper() {
  return (
    <OnboardingProvider>
      <Outlet />
    </OnboardingProvider>
  );
}