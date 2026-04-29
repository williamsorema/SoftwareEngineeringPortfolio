import React, { useState, useEffect } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useOnboarding } from '../../../context/OnboardingContext';
import { ADSChip } from '@sscatlas/atlas-design-system-react';
import './RegisterPage.css';
import askPolarisLogo from '../../../assets/images/register/ask_polaris.svg';

const RegisterPage: React.FC = () => {
    const [firstName, setFirstName] = useState('');
    const [lastName, setLastName] = useState('');
    const [email, setEmail] = useState('');
    const [isFormValid, setIsFormValid] = useState(false);
    const [error, setError] = useState<string | null>(null);
    const navigate = useNavigate();
    const { updateOnboardingData, resetOnboardingData } = useOnboarding();

    useEffect(() => {
        // Basic validation: check if all fields are non-empty
        // More complex email validation can be added later
        const isValid =
            firstName.trim() !== '' &&
            lastName.trim() !== '' &&
            email.trim() !== '' &&
            email.includes('@'); // Simple email check
        setIsFormValid(isValid);
    }, [firstName, lastName, email]);

    const handleInputChange =
        (setter: React.Dispatch<React.SetStateAction<string>>) =>
        (event: React.ChangeEvent<HTMLInputElement>) => {
            setter(event.target.value);
        };

    const handleSubmit = async () => {
        setError(null);

        if (isFormValid) {
            const name = `${firstName} ${lastName}`;

            try {
                const response = await fetch('/api/auth/register-basic', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({ Name: name, Email: email }),
                });

                if (response.ok) {
                    const data = await response.json();
                    console.log('Registration successful:', data);
                    if (data.UserID) {
                        // Reset all previous onboarding data first
                        resetOnboardingData();
                        // Now, update with the new user's essential info
                        updateOnboardingData({
                            userId: data.UserID,
                            firstName: firstName,
                            lastName: lastName,
                            email: email,
                        });
                        navigate('/profile-setup');
                    } else {
                        const errorMessage =
                            'Registration response did not contain a UserID.';
                        console.error(errorMessage);
                        setError(errorMessage);
                    }
                } else {
                    // Attempt to parse the error message from the backend's JSON response
                    let errorMessage = 'An unexpected error occurred.';
                    try {
                        const errorData = await response.json();
                        errorMessage = errorData.error || response.statusText;
                    } catch (e) {
                        // If the response isn't JSON, use the status text
                        errorMessage = response.statusText;
                    }
                    console.error('Registration failed:', errorMessage);
                    setError(errorMessage);
                }
            } catch (error) {
                const errorMessage =
                    'Failed to connect to the server. Please ensure it is running and accessible.';
                console.error('An error occurred during registration:', error);
                setError(errorMessage);
            }
        }
    };

    const handleFormSubmit = (event: React.FormEvent<HTMLFormElement>) => {
        event.preventDefault();
        handleSubmit();
    };

    return (
        <div className="register-page-container">
            <div className="register-form-wrapper">
                <img
                    src={askPolarisLogo}
                    alt="AskPolaris Logo"
                    className="register-logo-image"
                />
                <h1 className="register-title">Set up your account</h1>
                <p className="register-subtitle">
                    Create your new Polaris account
                </p>

                {error && <p className="register-error-message">{error}</p>}

                <form className="register-form" onSubmit={handleFormSubmit}>
                    <div className="form-row">
                        <input
                            type="text"
                            placeholder="First Name"
                            className="form-input"
                            name="firstName"
                            value={firstName}
                            onChange={handleInputChange(setFirstName)}
                        />
                        <input
                            type="text"
                            placeholder="Last Name"
                            className="form-input"
                            name="lastName"
                            value={lastName}
                            onChange={handleInputChange(setLastName)}
                        />
                    </div>
                    <input
                        type="email"
                        placeholder="Email Address"
                        className="form-input email-input"
                        name="email"
                        value={email}
                        onChange={handleInputChange(setEmail)}
                    />

                    <div
                        className={`btn btn-primary create-account-btn ${isFormValid ? 'form-valid' : ''}`}
                        onClick={isFormValid ? handleSubmit : undefined}
                        style={
                            !isFormValid
                                ? { cursor: 'not-allowed' }
                                : { cursor: 'pointer' }
                        }
                    >
                        <ADSChip>Create Account</ADSChip>
                    </div>

                    <div
                        className="btn btn-secondary cancel-btn"
                        onClick={() => navigate('/')}
                    >
                        <ADSChip>Cancel</ADSChip>
                    </div>
                </form>

                <div className="login-prompt">
                    <span>Already have an account?</span>
                    {/* We can replace '#' with the actual login route later */}
                    <Link to="/" className="login-link">
                        <ADSChip>Log In</ADSChip>
                    </Link>
                </div>
            </div>
        </div>
    );
};

export default RegisterPage;
