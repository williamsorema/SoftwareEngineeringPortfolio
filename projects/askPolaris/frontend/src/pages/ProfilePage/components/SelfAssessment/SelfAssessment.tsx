import { useState, useEffect } from 'react';
import { useAuth } from '../../../../context/AuthContext';
import './SelfAssessment.css';

interface AssessmentData {
    IT_knowledge_level: string;
    Comfort_Troubleshooting: string;
    IT_areas_self_confident: string;
    Frequency_of_requiring_IT_support: string;
    Typical_Support_Needs: string;
    Service_preference: string;
    Learning_Styles: string;
    Self_Resolution: string;
}

const questionMapping: Record<keyof AssessmentData, string> = {
    IT_knowledge_level: "What is your current level of IT knowledge?",
    Comfort_Troubleshooting: "How comfortable are you with troubleshooting IT issues on your own?",
    IT_areas_self_confident: "In which areas of IT are you most self-confident?",
    Frequency_of_requiring_IT_support: "How often do you find yourself requiring IT support?",
    Typical_Support_Needs: "What are your typical support needs?",
    Service_preference: "How would you prefer to receive IT support?",
    Learning_Styles: "What are your preferred learning styles for IT-related topics?",
    Self_Resolution: "How do you prefer to resolve IT issues?"
};

function SelfAssessment() {
    const { user } = useAuth();
    const [assessment, setAssessment] = useState<AssessmentData | null>(null);
    const [isLoading, setIsLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);

    useEffect(() => {
        if (user?.UserID) {
            fetch(`/api/comfort/assessment?user_id=${user.UserID}`)
                .then(response => {
                    if (response.ok) {
                        return response.json();
                    }
                    if (response.status === 404) {
                        throw new Error('No assessment found for this user.');
                    }
                    throw new Error('Failed to fetch assessment data.');
                })
                .then(data => {
                    setAssessment(data);
                    setIsLoading(false);
                })
                .catch(err => {
                    setError(err.message);
                    setIsLoading(false);
                });
        } else {
            setIsLoading(false);
            setError("User not found.");
        }
    }, [user]);

    if (isLoading) {
        return <div className="self-assessment-container">Loading...</div>;
    }

    if (error) {
        return <div className="self-assessment-container">{error}</div>;
    }

    if (!assessment) {
        return <div className="self-assessment-container">No assessment data to display.</div>;
    }

    return (
        <div className="self-assessment-container">
            <h3 className="title-large">Self-Assessment</h3>
            <div className="assessment-grid">
                {Object.keys(questionMapping).map(key => {
                    const answer = assessment[key as keyof AssessmentData];
                    return (
                        <div key={key} className="assessment-item">
                            <p className="assessment-question">{questionMapping[key as keyof AssessmentData]}</p>
                            <p className="assessment-answer">{Array.isArray(answer) ? answer.join(', ') : answer}</p>
                        </div>
                    );
                })}
            </div>
        </div>
    );
}

export default SelfAssessment; 