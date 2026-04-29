// context/AuthContext.tsx
import React, { createContext, useState, useEffect, useContext } from 'react';

// User Profile Interface
export interface User {
    UserID: string;
    Name: string;
    Email: string;
    Personnel_Type: string;
    Rank_Grade: string;
    Job_Title: string;
    Organization: string;
    Duty_Location: string;
    Profile_Picture_URL: string;
}

// Authentication Context Type
interface AuthContextType {
    user: User | null;
    login: (userData: User) => void;
    logout: () => void;
    isAuthenticated: boolean;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

// Authentication Provider
export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({
    children,
}) => {
    const [user, setUser] = useState<User | null>(null);
    const [loading, setLoading] = useState(true); // Loading State To Check Local Storage Before Setting Value To Null

    // Load User From Local Storage On Initial Render
    useEffect(() => {
        const storedUser = localStorage.getItem('user');
        if (storedUser) {
            setUser(JSON.parse(storedUser));
        }
        setLoading(false); // Page Set To Not Currently Loading
    }, []);

    // Login User And Save Data To Local Storage
    const login = (userData: User) => {
        setUser(userData);
        localStorage.setItem('user', JSON.stringify(userData));
    };

    // Logour User
    const logout = () => {
        setUser(null);
        localStorage.removeItem('user');
    };

    // We Do Not Render Children Until Local Storage Is Checked
    if (loading) return null;

    // Return The Context Provided
    return (
        <AuthContext.Provider
            value={{ user, login, logout, isAuthenticated: !!user?.UserID }}
        >
            {children}
        </AuthContext.Provider>
    );
};

// Authenticate User
export const useAuth = () => {
    const context = useContext(AuthContext);
    if (!context) throw new Error('useAuth must be used within AuthProvider');
    return context;
};
