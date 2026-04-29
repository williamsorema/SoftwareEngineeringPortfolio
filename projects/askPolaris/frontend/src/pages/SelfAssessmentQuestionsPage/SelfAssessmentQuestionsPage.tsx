import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { useOnboarding } from '../../context/OnboardingContext';
import { assessmentQuestions, AssessmentQuestion } from '../../data/assessmentQuestions';
import './SelfAssessmentQuestionsPage.css';
import PagesURL from '../../router/routes';
import { submitComfortAssessment } from '../../api/assessment';

interface Answers {
  [questionId: string]: string | number | string[];
}

const CheckIcon: React.FC<{ className?: string }> = ({ className }) => (
    <svg className={className} width="16" height="16" viewBox="0 0 16 16" fill="none" xmlns="http://www.w3.org/2000/svg">
        <path d="M13.3332 4L5.99984 11.3333L2.6665 8" stroke="white" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
    </svg>
);

const BackArrowIcon = () => (
    <svg width="24" height="24" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
        <path d="M19 12H5" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
        <path d="M12 19L5 12L12 5" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
    </svg>
);

const NextArrowIcon = () => (
    <svg width="24" height="24" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
        <path d="M5 12H19" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
        <path d="M12 5L19 12L12 19" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
    </svg>
);

const PaperPlaneIcon = () => (
    <svg width="20" height="20" viewBox="3 2.2 10 10" fill="none" xmlns="http://www.w3.org/2000/svg">
        <g transform="rotate(48 7 7)">
            <path d="M2.20813 7.14723L11.4167 2.58333L8.08375 11.209L6.56237 8.16708L2.20813 7.14723Z" fill="white"/>
        </g>
    </svg>
);

const ErrorIcon: React.FC = () => (
    <svg className="saq-error-icon" width="20" height="20" viewBox="0 0 20 20" fill="none" xmlns="http://www.w3.org/2000/svg">
        <path d="M10 18C14.4183 18 18 14.4183 18 10C18 5.58172 14.4183 2 10 2C5.58172 2 2 5.58172 2 10C2 14.4183 5.58172 18 10 18Z" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
        <path d="M10 13.5V10" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
        <path d="M10 6.5H10.01" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
    </svg>
);

const ProgressBar: React.FC<{ currentStep: number; totalSteps: number }> = ({ currentStep, totalSteps }) => {
    const progressPercent = totalSteps > 1 ? ((currentStep - 1) / (totalSteps - 1)) * 100 : 0;

    return (
        <div className="saq-progress-bar-container">
            <div className="saq-progress-bar">
                <div className="saq-progress-bar-track" />
                <div 
                    className="saq-progress-bar-fill" 
                    style={{ width: `calc(${progressPercent}% - 14px)` }} 
                />
                
                <div className="saq-progress-nodes">
                    {Array.from({ length: totalSteps }, (_, i) => {
                        const step = i + 1;
                        const isCompleted = step < currentStep;
                        return (
                            <div key={step} className={`saq-progress-node ${isCompleted ? 'completed' : ''}`}>
                                {isCompleted && <CheckIcon className="check-icon-svg" />}
                            </div>
                        );
                    })}
                </div>

                <div className="saq-progress-thumb" style={{ left: `${progressPercent}%` }}>
                    <PaperPlaneIcon />
                </div>
            </div>
            <div className="saq-progress-text">{`${currentStep} / ${totalSteps}`}</div>
        </div>
    );
};

const SelfAssessmentQuestionsPage: React.FC = () => {
    const navigate = useNavigate();
    const { onboardingData, updateOnboardingData } = useOnboarding();
    const [currentQuestionIndex, setCurrentQuestionIndex] = useState(0);
    const [answers, setAnswers] = useState<Answers>(() => onboardingData.itSelfAssessmentAnswers || {});
    const [error, setError] = useState<string | null>(null);

    const currentQuestion = assessmentQuestions[currentQuestionIndex];

    const handleAnswerChange = useCallback((questionId: string, value: string | number | string[]) => {
        setError(null);
        setAnswers(prevAnswers => ({
            ...prevAnswers,
            [questionId]: value,
        }));
    }, []);

    useEffect(() => {
        updateOnboardingData({ itSelfAssessmentAnswers: answers });
    }, [answers, updateOnboardingData]);

    useEffect(() => {
        // Set a default value for rating questions if one isn't set.
        if (currentQuestion.type === 'rating' && answers[currentQuestion.id] === undefined) {
            if (currentQuestion.options && currentQuestion.options.length > 0) {
                handleAnswerChange(currentQuestion.id, currentQuestion.options[0].value);
            }
        }
    }, [currentQuestion, answers, handleAnswerChange]);

    const handleNext = async () => {
        const currentAnswer = answers[currentQuestion.id];
        const isAnswered = currentAnswer !== undefined && (Array.isArray(currentAnswer) ? currentAnswer.length > 0 : true);

        if (!isAnswered) {
            setError("Required. Please provide an answer.");
            return;
        }

        if (currentQuestionIndex < assessmentQuestions.length - 1) {
            setCurrentQuestionIndex(prevIndex => prevIndex + 1);
        } else {
            updateOnboardingData({ itSelfAssessmentAnswers: answers });
            console.log('Self-assessment complete. Answers:', answers);

            const { userId, firstName, lastName } = onboardingData;
            const userName = `${firstName || ''} ${lastName || ''}`.trim();

            if (userId && userName) {
                try {
                    await submitComfortAssessment(answers, userId, userName);
                    console.log('Assessment submitted successfully');
                    navigate(PagesURL.profileConfirmation);
                } catch (error) {
                    console.error('Failed to submit assessment:', error);
                    setError('Failed to submit assessment. Please try again.');
                }
            } else {
                setError("User ID or Name not found in onboarding data. Cannot submit assessment.");
            }
        }
    };

    const handlePrevious = () => {
        setError(null);
        if (currentQuestionIndex > 0) {
            setCurrentQuestionIndex(prevIndex => prevIndex - 1);
        } else {
            navigate('/select-devices');
        }
    };

    const renderQuestionInput = (question: AssessmentQuestion) => {
        const answer = answers[question.id];

        switch (question.type) {
            case 'rating': {
                const options = question.options || [];
                if (!options.length) {
                    return <p>No options available.</p>;
                }

                const selectedIndex = options.findIndex(o => String(o.value) === String(answer));
                const currentIndex = selectedIndex > -1 ? selectedIndex : 0;

                const min = 0;
                const max = options.length - 1;

                const percentage = max > 0 ? (currentIndex / max) * 100 : 0;

                return (
                    <div className="saq-rating-container">
                        <div className="saq-slider-wrapper">
                            <input
                                type="range"
                                min={min}
                                max={max}
                                value={currentIndex}
                                onChange={(e) => {
                                    const newIndex = parseInt(e.target.value, 10);
                                    handleAnswerChange(question.id, options[newIndex].value);
                                }}
                                className="saq-slider"
                                style={{ '--percentage': `${percentage}%` } as React.CSSProperties}
                            />
                            <div className="saq-slider-track-dots">
                                {options.map((_, i) => (
                                    <span key={i} className="saq-slider-track-dot"></span>
                                ))}
                            </div>
                        </div>
                        <div className="saq-slider-labels">
                            {options.map((option, index) => {
                                if (options.length <= 1) {
                                    return <span className="saq-slider-label" style={{ textAlign: 'center', display: 'block' }}>{option.label}</span>;
                                }

                                const position = (index / (options.length - 1)) * 100;
                                const transform = 'translateX(-50%)';

                                return (
                                    <span
                                        className="saq-slider-label"
                                        key={option.label}
                                        style={{
                                            position: 'absolute',
                                            left: `${position}%`,
                                            transform: transform
                                        }}
                                    >
                                        {option.label}
                                    </span>
                                );
                            })}
                        </div>
                    </div>
                );
            }
            case 'multiple-choice':
                return (
                    <div className="saq-options-container">
                        {question.options?.map(option => (
                            <label key={option.value} className={`saq-option-card ${answer === option.value ? 'selected' : ''}`}>
                                <input
                                    type="radio"
                                    name={question.id}
                                    value={option.value}
                                    checked={answer === option.value}
                                    onChange={(e) => handleAnswerChange(question.id, e.target.value)}
                                    className="saq-option-radio"
                                />
                                <span className="saq-option-label">{option.label}</span>
                            </label>
                        ))}
                    </div>
                );
            case 'multiple-select': {
                const currentAnswers = (answer as string[] | undefined) || [];
                return (
                    <div className="saq-options-container">
                        {question.options?.map(option => (
                            <label key={option.value} className={`saq-option-card ${currentAnswers.includes(String(option.value)) ? 'selected' : ''}`}>
                                <input
                                    type="checkbox"
                                    name={question.id}
                                    value={option.value}
                                    checked={currentAnswers.includes(String(option.value))}
                                    onChange={(e) => {
                                        const selectedValue = String(option.value);
                                        const newAnswers = currentAnswers.includes(selectedValue)
                                            ? currentAnswers.filter(v => v !== selectedValue)
                                            : [...currentAnswers, selectedValue];
                                        handleAnswerChange(question.id, newAnswers);
                                    }}
                                    className="saq-option-checkbox"
                                />
                                <span className="saq-option-label">{option.label}</span>
                            </label>
                        ))}
                    </div>
                );
            }
            // Other cases like 'rating', 'text' can be added here if needed,
            // based on the designs for them. For now, we focus on multiple-choice.
            default:
                return <p>Unsupported question type: {question.type}</p>;
        }
    };

    if (!currentQuestion) {
        // This part can be styled as a completion page later.
        return (
            <div className="self-assessment-questions-page">
                <div className="saq-container">
                    <p>Assessment complete. Redirecting...</p>
                </div>
            </div>
        );
    }

    return (
        <div className="saq-page-container">
            <div className="saq-centered-content">
                <ProgressBar currentStep={currentQuestionIndex + 1} totalSteps={assessmentQuestions.length} />
                
                <div className="saq-question-card-container">
                    <div className="saq-card-content">
                        <div className="saq-question-header">
                            <div className="saq-question-title-line">
                                <span className={`saq-question-number ${error ? 'has-error' : ''}`}>Q{currentQuestionIndex + 1}</span>
                                {error && (
                                    <div className="saq-error-message">
                                        <ErrorIcon />
                                        <span>{error}</span>
                                    </div>
                                )}
                            </div>
                            <h1 className="saq-question-text">{currentQuestion.text}</h1>
                        </div>
                        {renderQuestionInput(currentQuestion)}
                    </div>

                    <div className="saq-navigation-buttons">
                        <button onClick={handlePrevious} className="saq-nav-button saq-back-button">
                            <span className="saq-nav-icon-wrapper">
                                <BackArrowIcon />
                            </span>
                            <span className="saq-nav-text">Back</span>
                        </button>
                        <button onClick={handleNext} className="saq-nav-button saq-next-button">
                            <span className="saq-nav-text">
                                {currentQuestionIndex === assessmentQuestions.length - 1 ? 'Finish' : 'Next'}
                            </span>
                            <span className="saq-nav-icon-wrapper">
                                <NextArrowIcon />
                            </span>
                        </button>
                    </div>
                </div>

            </div>
        </div>
    );
};

export default SelfAssessmentQuestionsPage; 