import React, { createContext, useState, useContext, ReactNode, useCallback, useEffect } from 'react';

// Interface for all data collected during onboarding
export interface OnboardingData {
  userId?: string;
  firstName?: string;
  lastName?: string;
  email?: string;
  personnelType?: string;
  rankGrade?: string;
  jobTitle?: string;
  organization?: string;
  dutyLocation?: string;
  profileImage?: string | null; // Can be a permanent server URL or a temporary Base64 Data URL
  selectedDevices?: string[];
  itSelfAssessmentAnswers?: any;
}

// Interface for the context value
interface OnboardingContextType {
  onboardingData: OnboardingData;
  updateOnboardingData: (newData: Partial<OnboardingData>) => void;
  resetOnboardingData: () => void;
}

// Create the context with a default value (can be undefined if you handle it carefully)
const OnboardingContext = createContext<OnboardingContextType | undefined>(undefined);

// Props for the provider
interface OnboardingProviderProps {
  children: ReactNode;
}

// A custom hook to keep state in sync with sessionStorage
function useStickyState<T>(defaultValue: T, key: string): [T, React.Dispatch<React.SetStateAction<T>>] {
  const [value, setValue] = useState<T>(() => {
    try {
      const stickyValue = window.sessionStorage.getItem(key);
      return stickyValue !== null
        ? JSON.parse(stickyValue)
        : defaultValue;
    } catch (error) {
      console.warn(`Error reading sessionStorage key “${key}”:`, error);
      return defaultValue;
    }
  });

  useEffect(() => {
    try {
      window.sessionStorage.setItem(key, JSON.stringify(value));
    } catch (error) {
      console.warn(`Error setting sessionStorage key “${key}”:`, error);
    }
  }, [key, value]);

  return [value, setValue];
}

// Provider component
export const OnboardingProvider: React.FC<OnboardingProviderProps> = ({ children }) => {
  const [onboardingData, setOnboardingData] = useStickyState<OnboardingData>({}, 'onboardingData');

  const updateOnboardingData = useCallback((newData: Partial<OnboardingData>) => {
    setOnboardingData(prevData => ({ ...prevData, ...newData }));
  }, [setOnboardingData]);

  const resetOnboardingData = useCallback(() => {
    setOnboardingData({});
    // The useEffect in useStickyState will automatically clear sessionStorage
  }, [setOnboardingData]);

  return (
    <OnboardingContext.Provider value={{ onboardingData, updateOnboardingData, resetOnboardingData }}>
      {children}
    </OnboardingContext.Provider>
  );
};

// Custom hook to use the OnboardingContext
export const useOnboarding = (): OnboardingContextType => {
  const context = useContext(OnboardingContext);
  if (context === undefined) {
    throw new Error('useOnboarding must be used within an OnboardingProvider');
  }
  return context;
}; 