import React, { useState, useEffect, useRef } from 'react';
import { useLocation, useNavigate } from 'react-router-dom'; // Import useNavigate
import Select from 'react-select'; // Import react-select
import './ProfileSetupPage.css';
import UploadPhotoModal from '../../../components/modals/UploadPhotoModal/UploadPhotoModal'; // Import the modal
import { useOnboarding, OnboardingData } from '../../../context/OnboardingContext'; // Import context hook and data type
import PagesURL from '../../../router/routes';
import { useAuth } from '../../../context/AuthContext';
import { getUserProfile } from '../../../api';

// Placeholder for a camera icon, replace with an actual SVG or Icon component later
// const CameraIcon = () => <span className="camera-icon-placeholder">📷</span>; // REMOVED old CameraIcon

const personnelTypeOptions = {
  'Military (Officer)': [
    '2 Lt', '1 Lt', 'Capt', 'Maj', 'Lt Col', 'Col', 'Brig Gen', 'Maj Gen', 'Lt Gen', 'Gen'
  ],
  'Military (Enlisted)': [
    'AB', 'Amn', 'A1C', 'SrA', 'Spc1', 'Spc2', 'Spc3', 'Spc4', 'Sgt', 'SSgt', 'TSgt', 'MSgt', '1st Sgt', 'SMSgt', 'CMSgt', 'CCM', 'CMSSF', 'CMSAF'
  ],
  'Civilian': [
    'GS-01', 'GS-02', 'GS-03', 'GS-04', 'GS-05', 'GS-06', 'GS-07', 'GS-08', 'GS-09', 'GS-10', 'GS-11', 'GS-12', 'GS-13', 'GS-14', 'GS-15',
    'NH-01', 'NH-02', 'NH-03', 'NH-04',
    'NJ-01', 'NJ-02', 'NJ-03', 'NJ-04',
    'NK-01', 'NK-02', 'NK-03', 'NK-04'
  ],
  'Contractor': ['Contractor']
};

const dutyLocations = [
  'Boulder, CO', 'Buckley SFB, CO', 'Cape Canaveral, FL', 'Cape Code SFS, MA', 'Clear SFB, AK',
  'Cheyenne Mountain SFS, CO', 'Colorado Springs, CO', 'Dahlgren, VA', 'Ft. Meade, MD', 'Hanscom AFB, MA',
  'Johnson Space Center, TX', 'Ka\'ena Point SFS, HI', 'Kennedy Space Center, FL', 'Kirtland AFB, NM',
  'Los Angeles AFB, CA', 'Maui SFC, HI', 'New Boston SFS, NH', 'Patrick SFB, FL', 'Pentagon, DC',
  'Peterson SFB, CO', 'Pituffik SB, Greenland', 'RAF Ascension Island', 'RAF Feltwell, UK',
  'RAF Flyingdales, UK', 'RAF Oakhanger, UK', 'Schriever SFB, CO', 'Vandenberg SFB, CA'
];

// Helper to convert a Blob to a Base64 Data URL
const blobToDataUrl = (blob: Blob): Promise<string> => {
    return new Promise((resolve, reject) => {
        const reader = new FileReader();
        reader.onloadend = () => resolve(reader.result as string);
        reader.onerror = reject;
        reader.readAsDataURL(blob);
    });
};

const ProfileSetupPage: React.FC = () => {
  const location = useLocation();
  const navigate = useNavigate(); // For navigation
  const { onboardingData, updateOnboardingData } = useOnboarding();
  const { login } = useAuth();
  const routeState = location.state as { firstName?: string, lastName?: string, email?: string } | null;

  // Initialize from context or route state/fallbacks
  const initialFirstName = onboardingData.firstName || routeState?.firstName || "Jeffrey";
  const initialLastName = onboardingData.lastName || routeState?.lastName || "Smith";
  const initialEmail = onboardingData.email || routeState?.email || "jeffrey.smith.3@spaceforce.mil";

  const userName = `${initialFirstName} ${initialLastName}`.trim();
  const userEmail = initialEmail;
  const userInitials = `${initialFirstName[0] || ''}${initialLastName[0] || ''}`.toUpperCase();

  // Local state for form fields, initialized from context or defaults
  const [personnelType, setPersonnelType] = useState(onboardingData.personnelType || 'Military (Officer)');
  const [rankGrade, setRankGrade] = useState<string | null>(onboardingData.rankGrade || null);
  const [jobTitle, setJobTitle] = useState(onboardingData.jobTitle || '');
  const [organization, setOrganization] = useState(onboardingData.organization || '');
  const [dutyLocation, setDutyLocation] = useState(onboardingData.dutyLocation || '');
  const [showUploadModal, setShowUploadModal] = useState(false); // State for modal visibility
  const [errors, setErrors] = useState<{ [key: string]: string }>({});
  const [currentRankGradeOptions, setCurrentRankGradeOptions] = useState<string[]>([]);
  const [imagePreview, setImagePreview] = useState<string | null>(null); // Local state for temporary preview
  const isInitialMount = useRef(true);

  // Format duty locations for react-select
  const dutyLocationOptions = dutyLocations.map(loc => ({ value: loc, label: loc }));
  // Format rank/grade options for react-select
  const formattedRankGradeOptions = currentRankGradeOptions.map(opt => ({ value: opt, label: opt }));

  // Effect to sync routeState (from RegisterPage) to context if not already there
  useEffect(() => {
    const dataToUpdate: Partial<OnboardingData> = {};
    if (!onboardingData.firstName && routeState?.firstName) {
      dataToUpdate.firstName = routeState.firstName;
    }
    if (!onboardingData.lastName && routeState?.lastName) {
      dataToUpdate.lastName = routeState.lastName;
    }
    if (!onboardingData.email && routeState?.email) {
      dataToUpdate.email = routeState.email;
    }
    if (Object.keys(dataToUpdate).length > 0) {
      updateOnboardingData(dataToUpdate);
    }
  }, [routeState, onboardingData.firstName, onboardingData.lastName, onboardingData.email, updateOnboardingData]);

  // Effect to update context when local form state changes (includes profileImage string)
  useEffect(() => {
    // Create a new object for update to ensure immutability and trigger context update properly
    const currentDataForContext: Partial<OnboardingData> = {
      personnelType, 
      rankGrade: rankGrade ?? '', // Pass empty string if rankGrade is null
      jobTitle, 
      organization, 
      dutyLocation,
    };
    updateOnboardingData(currentDataForContext);
  }, [personnelType, rankGrade, jobTitle, organization, dutyLocation, updateOnboardingData]);

  // Effect to update Rank/Grade options and reset Rank/Grade when personnelType changes
  useEffect(() => {
    const options = personnelTypeOptions[personnelType as keyof typeof personnelTypeOptions] || [];
    setCurrentRankGradeOptions(options);

    if (personnelType === 'Contractor') {
      setRankGrade('Contractor');
      return;
    }

    // On subsequent changes to personnelType, reset the rank.
    // This avoids resetting on the initial render, preserving any rank loaded from context.
    if (isInitialMount.current) {
      isInitialMount.current = false;
    } else {
      setRankGrade(null); // Reset to null to clear the Select component
    }
  }, [personnelType]);

  const handleAvatarOrUploadButtonClick = () => {
    setShowUploadModal(true);
  };

  const handleModalClose = () => {
    console.log('[ProfileSetupPage] handleModalClose called, setting showUploadModal to false');
    setShowUploadModal(false);
  };

  const handleUploadFromModal = async (blob: Blob) => {
    console.log("handleUploadFromModal called with:", blob);
    try {
      const dataUrl = await blobToDataUrl(blob);
      setImagePreview(dataUrl); // Set the local preview for immediate display
      updateOnboardingData({ profileImage: dataUrl }); // Update context for submission
    } catch (error) {
      console.error("Error converting blob to data URL:", error);
      alert("There was an error processing the image. Please try another one.");
    }
  };

  const validateForm = () => {
    const newErrors: { [key: string]: string } = {};
    if (!personnelType) newErrors.personnelType = 'This field is required.';
    if (personnelType !== 'Contractor' && !rankGrade) newErrors.rankGrade = 'This field is required.';
    if (!jobTitle) newErrors.jobTitle = 'This field is required.';
    if (!organization) newErrors.organization = 'This field is required.';
    if (!dutyLocation) newErrors.dutyLocation = 'This field is required.';
    
    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  const handleNext = async () => {
    if (!onboardingData.userId) {
      console.error("User ID is missing, cannot complete profile setup.");
      alert("A critical error occurred. User ID is missing.");
      return;
    }

    if (!validateForm()) {
      console.log("Form is not valid.");
      return;
    }

    const wasImageUploadedByUser = onboardingData.profileImage && onboardingData.profileImage.startsWith('data:image');
    let finalImageUrl = onboardingData.profileImage || ''; // This could be a data: url, a permanent https: url, or empty.

    // Scenario 1: No image has been set at all. Generate initials, upload, get URL for backend.
    if (!finalImageUrl) {
      try {
        const initialsBlob = await generateInitialsImage(userInitials);
        const formData = new FormData();
        formData.append('user_id', onboardingData.userId);
        formData.append('image', initialsBlob, 'profile.png');
        
        const uploadResponse = await fetch('/api/profile-picture/upload', { method: 'POST', body: formData });
        
        if (!uploadResponse.ok) {
          alert("Could not create a default profile picture. Please try again or upload one manually.");
          return;
        }
        const result = await uploadResponse.json();
        finalImageUrl = result.profile_picture_url; // Use this for the backend, but DO NOT save to context.
      } catch (error) {
        alert("An error occurred while creating the default profile picture.");
        return;
      }
    } 
    // Scenario 2: The user just uploaded a new image (it's a data URL). Upload it and get the permanent URL.
    else if (wasImageUploadedByUser) {
      try {
        const response = await fetch(finalImageUrl);
        const blob = await response.blob();
        const formData = new FormData();
        formData.append('user_id', onboardingData.userId);
        formData.append('image', blob, 'profile.png');

        const uploadResponse = await fetch('/api/profile-picture/upload', { method: 'POST', body: formData });

        if (!uploadResponse.ok) {
          alert("The selected profile picture could not be uploaded. Please try again.");
          return;
        }
        const result = await uploadResponse.json();
        finalImageUrl = result.profile_picture_url; // This permanent URL WILL be saved to context on success.
      } catch (error) {
        alert("An error occurred while uploading the profile picture.");
        return;
      }
    }

    // At this point, finalImageUrl is the URL to send to the backend.
    const expandedData = {
      UserID: onboardingData.userId,
      Personnel_Type: onboardingData.personnelType,
      Rank_Grade: onboardingData.rankGrade,
      Job_Title: onboardingData.jobTitle,
      Organization: onboardingData.organization,
      Duty_Location: onboardingData.dutyLocation,
      Profile_Picture_URL: finalImageUrl,
    };

    try {
      const response = await fetch('/api/auth/register-expanded', {
        method: 'PUT',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(expandedData),
      });

      if (response.ok) {
        console.log('Expanded registration successful');
        
        // Fetch the full user profile to get all details
        const profileResponse = await getUserProfile(onboardingData.userId);
        if (profileResponse.success) {
            // Log in the new user to update the auth context
            login(profileResponse.user);
            console.log('New user logged in, auth context updated.');
            navigate(PagesURL.selectDevices);
        } else {
            // Handle case where profile fetch fails after registration
            alert('Could not fetch user profile after registration. Please try logging in.');
            navigate(PagesURL.landing);
        }
      } else {
        const errorText = await response.text();
        console.error('Expanded registration failed:', errorText);
        alert(`Failed to save profile details: ${errorText}`);
      }
    } catch (error) {
      console.error('An error occurred during expanded registration:', error);
      alert(`An error occurred while saving your profile: ${error}`);
    }
  };

  return (
    <div className="profile-setup-page">
      <div className="profile-setup-container">
        <header className="profile-header">
          <div className="avatar-section">
            <div className="avatar-circle" onClick={handleAvatarOrUploadButtonClick}>
              {imagePreview || onboardingData.profileImage ? (
                <img src={imagePreview || onboardingData.profileImage || ''} alt="Profile" className="profile-pic-preview" />
              ) : (
                <span className="avatar-initials">{userInitials || '??'}</span>
              )}
              <div className="avatar-upload-trigger">
                {/* <CameraIcon /> */}
                <span className="material-symbols-outlined">add_a_photo</span> {/* ADDED Google Fonts Icon */}
              </div>
            </div>
            <button type="button" className="upload-text-button" onClick={handleAvatarOrUploadButtonClick}>
              <span>Upload Profile</span> {/* CHANGED back to Upload Profile */}
              <span>Photo</span>
            </button>
          </div>
          <div className="user-details">
            <h2>{userName || 'User Name'}</h2>
            <p>{userEmail || 'user@example.com'}</p>
          </div>
        </header>

        <main className="profile-form-section">
          <h3>Your Info</h3>
          <p className="required-text">* Required</p>

          <form noValidate>
            <div className="form-group personnel-type-group">
              <span id="personnelTypeLabel" className="form-label">Personnel Type *</span>
              {errors.personnelType && <p className="validation-error-field">{errors.personnelType}</p>}
              <div className="radio-group" role="radiogroup" aria-labelledby="personnelTypeLabel">
                {[ 'Military (Officer)', 'Military (Enlisted)', 'Civilian', 'Contractor'].map(type => (
                  <label key={type} className="radio-label">
                    <input 
                      type="radio" 
                      name="personnelType" 
                      value={type} 
                      checked={personnelType === type}
                      onChange={(e) => setPersonnelType(e.target.value)}
                    /> 
                    {type}
                  </label>
                ))}
              </div>
            </div>

            <div className="form-row">
              <div className="form-group">
                <label htmlFor="rankGrade">Rank/Grade *</label>
                {errors.rankGrade && <p className="validation-error-field">{errors.rankGrade}</p>}
                {personnelType === 'Contractor' ? (
                  <p className="form-control-static">Contractor</p> // Display static text for Contractor
                ) : (
                  <Select
                    key={personnelType} // Add key to force re-render on personnelType change
                    id="rankGrade" 
                    value={rankGrade ? formattedRankGradeOptions.find(option => option.value === rankGrade) : null}
                    onChange={(selectedOption) => setRankGrade(selectedOption ? selectedOption.value : null)}
                    options={formattedRankGradeOptions}
                    className={`form-control-react-select ${errors.rankGrade ? 'is-invalid' : ''}`}
                    classNamePrefix="react-select"
                    placeholder="Select Rank/Grade"
                    isClearable
                    isSearchable // You might want to set this to false if the lists are short
                    styles={{
                      control: (baseStyles, state) => ({
                        ...baseStyles,
                        backgroundColor: 'white',
                        border: state.isFocused ? '1px solid var(--ui-deep-space-blue-800, #003A6C)' : '1px solid #aaa',
                        boxShadow: state.isFocused ? '0 0 0 0.2rem rgba(0, 58, 108, 0.25)' : '0 2px 4px rgba(0, 0, 0, 0.15)',
                        borderRadius: '4px',
                        minHeight: 'calc(1.5em + .75rem + 2px)',
                        height: 'calc(1.5em + .75rem + 2px)',
                        padding: '0rem 0.1rem',
                      }),
                      valueContainer: (baseStyles) => ({
                        ...baseStyles,
                        padding: '0px 6px',
                      }),
                      input: (baseStyles) => ({
                        ...baseStyles,
                        paddingTop: '0.15rem',
                        paddingBottom: '0.15rem',
                        margin: '0px',
                      }),
                      placeholder: (baseStyles) => ({
                        ...baseStyles,
                        marginLeft: '2px',
                        marginRight: '2px',
                        color: '#6c757d'
                      }),
                      menu: (baseStyles) => ({
                        ...baseStyles,
                        backgroundColor: 'white',
                        border: '1px solid #aaa',
                        boxShadow: '0 2px 4px rgba(0, 0, 0, 0.15)',
                        borderRadius: '4px',
                      }),
                      option: (baseStyles, state) => ({
                        ...baseStyles,
                        backgroundColor: state.isSelected ? 'var(--ui-deep-space-blue-800, #003A6C)' : state.isFocused ? '#e9ecef' : 'white',
                        color: state.isSelected ? 'white' : 'black',
                        ':active': {
                          ...baseStyles[':active'],
                          backgroundColor: !state.isDisabled
                            ? state.isSelected
                              ? 'var(--ui-deep-space-blue-800, #003A6C)'
                              : '#d4d6d8'
                            : undefined,
                        },
                      }),
                    }}
                  />
                )}
                {personnelType !== 'Contractor' && <small>Scroll and select your rank/grade</small>}
              </div>

              <div className="form-group">
                <label htmlFor="jobTitle">Job Title *</label>
                {errors.jobTitle && <p className="validation-error-field">{errors.jobTitle}</p>}
                <input 
                  type="text" 
                  id="jobTitle" 
                  value={jobTitle} 
                  onChange={(e) => setJobTitle(e.target.value)} 
                  className={`form-control ${errors.jobTitle ? 'is-invalid' : ''}`}
                  placeholder="Ex. Program Manager" // Ensured placeholder is present
                  autoComplete="organization-title"
                />
                <small>Add your job title or position</small>
              </div>
            </div>

            <div className="form-row">
              <div className="form-group">
                <label htmlFor="organization">Organization *</label>
                {errors.organization && <p className="validation-error-field">{errors.organization}</p>}
                <input 
                  type="text" 
                  id="organization" 
                  value={organization} 
                  placeholder="Search and select organization"
                  onChange={(e) => setOrganization(e.target.value)} 
                  className={`form-control ${errors.organization ? 'is-invalid' : ''}`}
                  autoComplete="organization"
                />
                <small>Type to add your organization</small>
              </div>

              <div className="form-group">
                <label htmlFor="dutyLocation">Duty Location *</label>
                {errors.dutyLocation && <p className="validation-error-field">{errors.dutyLocation}</p>}
                <Select
                  id="dutyLocation" 
                  value={dutyLocationOptions.find(option => option.value === dutyLocation)}
                  onChange={(selectedOption) => setDutyLocation(selectedOption ? selectedOption.value : '')}
                  options={dutyLocationOptions}
                  className={`form-control-react-select ${errors.dutyLocation ? 'is-invalid' : ''}`}
                  classNamePrefix="react-select" // Important for styling internal components
                  placeholder="Select Duty Station"
                  isClearable
                  isSearchable
                  styles={{
                    control: (baseStyles, state) => ({
                      ...baseStyles,
                      backgroundColor: 'white',
                      border: state.isFocused ? '1px solid var(--ui-deep-space-blue-800, #003A6C)' : '1px solid #aaa',
                      boxShadow: state.isFocused ? '0 0 0 0.2rem rgba(0, 58, 108, 0.25)' : '0 2px 4px rgba(0, 0, 0, 0.15)',
                      borderRadius: '4px',
                      minHeight: 'calc(1.5em + .75rem + 2px)', // Match form-control padding
                      height: 'calc(1.5em + .75rem + 2px)',
                      padding: '0rem 0.1rem', // Minimal padding as react-select has internal padding
                    }),
                    valueContainer: (baseStyles) => ({
                        ...baseStyles,
                        padding: '0px 6px', // Adjust padding for the value container
                    }),
                    input: (baseStyles) => ({
                        ...baseStyles,
                        paddingTop: '0.15rem',
                        paddingBottom: '0.15rem',
                        margin: '0px',
                    }),
                    placeholder: (baseStyles) => ({
                        ...baseStyles,
                        marginLeft: '2px',
                        marginRight: '2px',
                        color: '#6c757d' // Standard placeholder color
                    }),
                    menu: (baseStyles) => ({
                      ...baseStyles,
                      backgroundColor: 'white',
                      border: '1px solid #ccc',
                      boxShadow: '0 2px 4px rgba(0, 0, 0, 0.1)',
                      borderRadius: '4px',
                    }),
                    option: (baseStyles, state) => ({
                      ...baseStyles,
                      backgroundColor: state.isSelected ? 'var(--ui-deep-space-blue-800, #003A6C)' : state.isFocused ? '#e9ecef' : 'white',
                      color: state.isSelected ? 'white' : 'black',
                      ':active': {
                        ...baseStyles[':active'],
                        backgroundColor: !state.isDisabled
                          ? state.isSelected
                            ? 'var(--ui-deep-space-blue-800, #003A6C)'
                            : '#d4d6d8'
                          : undefined,
                      },
                    }),
                  }}
                />
                <small>Your assigned duty station, not your work location</small>
              </div>
            </div>
          </form>
        </main>

        <footer className="profile-setup-footer">
          <button type="button" className="btn btn-primary next-step-btn form-valid" onClick={handleNext}>Next: Your Devices</button>
          <button type="button" className="btn btn-secondary cancel-btn-profile" onClick={() => navigate(-1)}>Cancel</button>
        </footer>
      </div>
      {showUploadModal && (
        <UploadPhotoModal 
          onClose={handleModalClose} 
          onUpload={handleUploadFromModal} 
        />
      )}
    </div>
  );
};

const generateInitialsImage = (initials: string): Promise<Blob> => {
  return new Promise((resolve, reject) => {
      const canvas = document.createElement('canvas');
      const size = 200; // Image size
      canvas.width = size;
      canvas.height = size;
      const context = canvas.getContext('2d');

      if (!context) {
          return reject(new Error('Could not get canvas context'));
      }

      // Background color for the circle
      context.fillStyle = '#003A6C'; // Atlas Deep Space Blue
      context.beginPath();
      context.arc(size / 2, size / 2, size / 2, 0, 2 * Math.PI);
      context.fill();

      // Text properties
      context.fillStyle = '#FFFFFF'; // White text
      context.font = `bold ${size / 2.5}px 'Segoe UI', 'Roboto', 'Helvetica Neue', Arial, sans-serif`;
      context.textAlign = 'center';
      context.textBaseline = 'middle';

      // Draw text
      context.fillText(initials, size / 2, size / 2 + 2); // Small vertical adjustment for better centering

      // Convert to blob
      canvas.toBlob(blob => {
          if (blob) {
              resolve(blob);
          } else {
              reject(new Error('Canvas to Blob conversion failed'));
          }
      }, 'image/png');
  });
};

export default ProfileSetupPage; 