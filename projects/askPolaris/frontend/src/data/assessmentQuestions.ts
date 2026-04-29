export type QuestionType = 'multiple-choice' | 'rating' | 'text' | 'multiple-select';

export interface QuestionOption {
    value: string | number;
    label: string;
}

export interface AssessmentQuestion {
    id: string;
    text: string;
    type: QuestionType;
    options?: QuestionOption[]; // For multiple-choice or rating scales
    // Add any other properties a question might need, e.g., subtext, character_limit for text
}

export const assessmentQuestions: AssessmentQuestion[] = [
    {
        id: 'q1_it_knowledge',
        text: 'How would you rate your overall IT knowledge?',
        type: 'multiple-choice',
        options: [
            { value: 'Beginner', label: 'Beginner' },
            { value: 'Intermediate', label: 'Intermediate' },
            { value: 'Advanced', label: 'Advanced' },
            { value: 'Expert', label: 'Expert' },
        ],
    },
    {
        id: 'q2_troubleshooting_comfort',
        text: 'How comfortable are you with troubleshooting IT issues on your own?',
        type: 'rating',
        options: [
            { value: 1, label: '1' },
            { value: 2, label: '2' },
            { value: 3, label: '3' },
            { value: 4, label: '4' },
            { value: 5, label: '5' },
        ],
    },
    {
        id: 'q3_confident_areas',
        text: 'Which IT areas do you feel confident in? (Select all that apply)',
        type: 'multiple-select',
        options: [
            { value: 'Basic computer use (e.g., emails, documents, browsing)', label: 'Basic computer use (e.g., emails, documents, browsing)' },
            { value: 'Software installation and troubleshooting', label: 'Software installation and troubleshooting' },
            { value: 'Network and connectivity issues', label: 'Network and connectivity issues' },
            { value: 'Hardware issues (e.g., laptops, printers)', label: 'Hardware issues (e.g., laptops, printers)' },
            { value: 'Cybersecurity and data protection', label: 'Cybersecurity and data protection' },
            { value: 'Advanced IT tasks (e.g., scripting, system admin)', label: 'Advanced IT tasks (e.g., scripting, system admin)' },
        ],
    },
    {
        id: 'q4_support_frequency',
        text: 'How often do you require IT service and support?',
        type: 'multiple-choice',
        options: [
            { value: 'Frequently (multiple times a week)', label: 'Frequently (multiple times a week)' },
            { value: 'Occasionally (once or twice a month)', label: 'Occasionally (once or twice a month)' },
            { value: 'Rarely (a few times a year)', label: 'Rarely (a few times a year)' },
            { value: 'Almost never', label: 'Almost never' },
        ],
    },
    {
        id: 'q5_self_fixing_likelihood',
        text: 'How likely are you to try fixing an issue yourself before contacting IT?',
        type: 'rating',
        options: [
            { value: 1, label: 'Never' },
            { value: 2, label: 'Rarely' },
            { value: 3, label: 'Sometimes' },
            { value: 4, label: 'Always' },
        ],
    },
    {
        id: 'q6_support_type',
        text: 'What kind of support do you typically need? (Select all that apply)',
        type: 'multiple-select',
        options: [
            { value: 'General IT troubleshooting', label: 'General IT troubleshooting' },
            { value: 'Software assistance', label: 'Software assistance' },
            { value: 'Network and connectivity issues', label: 'Network and connectivity issues' },
            { value: 'Security concerns', label: 'Security concerns' },
            { value: 'Hardware and device setup', label: 'Hardware and device setup' },
        ],
    },
    {
        id: 'q7_preferred_guidance',
        text: 'Do you prefer: (Select all that apply)',
        type: 'multiple-select',
        options: [
            { value: 'Step-by-step guidance', label: 'Step-by-step guidance' },
            { value: 'Quick solutions with minimal interaction', label: 'Quick solutions with minimal interaction' },
            { value: 'Advanced documentation and self-service tools', label: 'Advanced documentation and self-service tools' },
        ],
    },
    {
        id: 'q8_learning_style',
        text: 'What is your preferred learning style?',
        type: 'multiple-choice',
        options: [
            { value: 'Visual - I learn best with images, diagrams, or video tutorials', label: 'Visual - I learn best with images, diagrams, or video tutorials' },
            { value: 'Auditory - I prefer listening to explanations or podcasts', label: 'Auditory - I prefer listening to explanations or podcasts' },
            { value: 'Reading/Writing - I like detailed guides, FAQs, and written instructions', label: 'Reading/Writing - I like detailed guides, FAQs, and written instructions' },
            { value: 'Kinesthetic - I learn best by doing, experimenting, or interactive demos', label: 'Kinesthetic - I learn best by doing, experimenting, or interactive demos' },
        ],
    },
]; 