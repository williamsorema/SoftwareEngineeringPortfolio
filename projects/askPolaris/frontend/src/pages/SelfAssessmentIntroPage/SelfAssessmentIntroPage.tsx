import React from 'react';
import './SelfAssessmentIntroPage.css';
import polarisAssessmentGraphic from '../../assets/images/onboarding/Polaris_Assessment_Graphic.png'; // Import the image
import { useNavigate } from 'react-router-dom'; // Added import

const SelfAssessmentIntroPage: React.FC = () => {
  const navigate = useNavigate(); // Added useNavigate hook

  const handleStartAssessment = () => {
    // TODO: Implement navigation to the first assessment question page
    console.log('Start Self Assessment button clicked, navigating to /self-assessment-questions');
    navigate('/self-assessment-questions'); // Navigate to the new device selection page
  };

  return (
    <div className="self-assessment-intro-container">
      <h1 className="intro-main-title">Tell us about your IT experience</h1>
      
      <div className="intro-main-content">
        <div className="intro-left-column">
          <img 
            src={polarisAssessmentGraphic} 
            alt="Polaris IT Assessment Graphic" 
            className="intro-graphic"
          />
        </div>
        <div className="intro-right-column">
          <h2 className="intro-subtitle">
            <span role="img" aria-label="Waving hand">👋</span> Make Polaris Work Better for You
          </h2>
          <p className="intro-description">
            Taking this quick self-assessment helps deliver faster, smarter support 
            personalized just for you—whether you're just starting out or an IT pro.
          </p>
          <p className="intro-time-commitment">
            It takes 1-2 minutes. Zero stress. Max support. <span role="img" aria-label="Rocket">🚀</span>
          </p>
          <button 
            type="button" 
            className="btn-lets-get-started"
            onClick={handleStartAssessment}
          >
            Let's Get Started <span className="arrow">→</span>
          </button>
        </div>
      </div>
    </div>
  );
};

export default SelfAssessmentIntroPage; 