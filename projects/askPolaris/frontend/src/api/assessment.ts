import { assessmentQuestions } from '../data/assessmentQuestions';

interface AssessmentResponse {
    [key: string]: string | string[] | number;
}

export const submitComfortAssessment = async (responses: AssessmentResponse, userId: string, userName: string) => {
    try {
        // Transform responses to match the backend model precisely.
        const formattedData = {
            UserID: userId,
            UserName: userName,
            IT_knowledge_level: String(responses.q1_it_knowledge || ''),
            Comfort_Troubleshooting: String(responses.q2_troubleshooting_comfort || ''),
            IT_areas_self_confident: (responses.q3_confident_areas as string[] || []).join(','),
            Frequency_of_requiring_IT_support: String(responses.q4_support_frequency || ''),
            Self_Resolution: String(responses.q5_self_fixing_likelihood || ''),
            Typical_Support_Needs: (responses.q6_support_type as string[] || []).join(','),
            Service_preference: (responses.q7_preferred_guidance as string[] || []).join(','),
            Learning_Styles: String(responses.q8_learning_style || ''),
        };

        const response = await fetch('/api/comfort/submit', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(formattedData)
        });

        if (!response.ok) {
            // Throw an error with more context for easier debugging.
            const errorBody = await response.text();
            throw new Error(`Failed to submit assessment. Status: ${response.status}. Body: ${errorBody}`);
        }

        return await response.json();
    } catch (error) {
        console.error('Error submitting assessment:', error);
        throw error;
    }
};

// Export the questions for use in your UI components
export { assessmentQuestions }; 