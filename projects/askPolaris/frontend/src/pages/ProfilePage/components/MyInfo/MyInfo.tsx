import React, { useState, useEffect, useRef } from 'react';
import Select from 'react-select';
import './MyInfo.css';
import { useAuth } from '../../../../context/AuthContext';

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

const dutyLocationOptions = dutyLocations.map((loc) => ({
    value: loc,
    label: loc,
}));

function MyInfo({ onProfileUpdate }: { onProfileUpdate: () => void }) {
    const { user, login } = useAuth();
    const [isEditMode, setIsEditMode] = useState(false);

    const [personnelType, setPersonnelType] = useState('');
    const [rankGrade, setRankGrade] = useState<string | null>('');
    const [jobTitle, setJobTitle] = useState('');
    const [organization, setOrganization] = useState('');
    const [dutyLocation, setDutyLocation] = useState('');
    const isInitialMount = useRef(true);
    const previousPersonnelType = useRef<string>('');

    const [currentRankGradeOptions, setCurrentRankGradeOptions] = useState<
        { value: string; label: string }[]
    >([]);

    useEffect(() => {
        if (user) {
            setPersonnelType(user.Personnel_Type || '');
            setRankGrade(user.Rank_Grade || null);
            setJobTitle(user.Job_Title || '');
            setOrganization(user.Organization || '');
            setDutyLocation(user.Duty_Location || '');
        }
    }, [user]);

    useEffect(() => {
        const options =
            personnelTypeOptions[
                personnelType as keyof typeof personnelTypeOptions
            ] || [];
        setCurrentRankGradeOptions(
            options.map((opt) => ({ value: opt, label: opt }))
        );

        if (personnelType === 'Contractor') {
            setRankGrade('Contractor');
            return;
        }

        // Only clear rankGrade if the personnel type actually changed (not on initial mount or edit mode change)
        if (
            previousPersonnelType.current &&
            previousPersonnelType.current !== personnelType &&
            isEditMode
        ) {
            setRankGrade(null);
        }

        previousPersonnelType.current = personnelType;
    }, [personnelType, isEditMode]);

    if (!user) {
        return <div>Loading...</div>;
    }

    const handleEdit = () => setIsEditMode(true);

    const handleCancel = () => {
        if (user) {
            setPersonnelType(user.Personnel_Type || '');
            setRankGrade(user.Rank_Grade || null);
            setJobTitle(user.Job_Title || '');
            setOrganization(user.Organization || '');
            setDutyLocation(user.Duty_Location || '');
        }
        setIsEditMode(false);
    };

    const handleSave = async () => {
        if (!user?.UserID) {
            console.error('Save failed: User ID is missing.');
            alert('Error: User ID is missing.');
            return;
        }

        console.log(
            `[MyInfo] Attempting to save profile for UserID: ${user.UserID}`
        );

        const payload = {
            UserID: user.UserID,
            Personnel_Type: personnelType,
            Rank_Grade: rankGrade || '',
            Job_Title: jobTitle,
            Organization: organization,
            Duty_Location: dutyLocation,
            Profile_Picture_URL: user.Profile_Picture_URL || '',
        };

        try {
            console.log(
                '[MyInfo] Sending PUT request to /api/auth/register-expanded with payload:',
                payload
            );
            const response = await fetch('/api/auth/register-expanded', {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload),
            });

            if (!response.ok) {
                const errorData = await response.json();
                console.error('[MyInfo] API error:', errorData);
                throw new Error(
                    errorData.message || 'Failed to update profile.'
                );
            }

            console.log('[MyInfo] Profile updated successfully via API.');
            const updatedUser = { ...user, ...payload };
            login(updatedUser);
            setIsEditMode(false);
            onProfileUpdate();
        } catch (error) {
            console.error('[MyInfo] Failed to save profile:', error);
            alert(`Error saving profile: ${(error as Error).message}`);
        }
    };

    const rankGradeValue = rankGrade
        ? currentRankGradeOptions.find((opt) => opt.value === rankGrade)
        : null;
    const dutyLocationValue = dutyLocationOptions.find(
        (opt) => opt.value === dutyLocation
    );

    return (
        <div className="mip-my-info">
            <h3>My Info</h3>
            <p>* Required</p>

            <form className="mip-my-info-form">
                <div className="mip-form-group">
                    <label>Personnel Type *</label>
                    <div className="mip-radio-group">
                        {Object.keys(personnelTypeOptions).map((pt) => (
                            <label key={pt}>
                                <input
                                    type="radio"
                                    name="personnelType"
                                    value={pt}
                                    checked={personnelType === pt}
                                    onChange={(e) =>
                                        setPersonnelType(e.target.value)
                                    }
                                    disabled={!isEditMode}
                                />
                                {pt}
                            </label>
                        ))}
                    </div>
                </div>

                <div className="mip-form-row">
                    <div className="mip-form-group">
                        <label htmlFor="rank">Rank/Grade *</label>
                        <div className="mip-form-control-react-select">
                            <Select
                                key={personnelType}
                                inputId="rank"
                                options={currentRankGradeOptions}
                                value={rankGradeValue}
                                onChange={(option) =>
                                    setRankGrade(option?.value || null)
                                }
                                isDisabled={
                                    !isEditMode ||
                                    personnelType === 'Contractor'
                                }
                                placeholder="Select Rank/Grade"
                                classNamePrefix="react-select"
                            />
                        </div>
                        <p className="body-small">
                            Scroll and select your rank/grade
                        </p>
                    </div>
                    <div className="mip-form-group">
                        <label htmlFor="job-title">Job Title *</label>
                        <input
                            type="text"
                            id="job-title"
                            value={jobTitle}
                            onChange={(e) => setJobTitle(e.target.value)}
                            disabled={!isEditMode}
                            placeholder="Ex. Program Manager"
                        />
                        <p className="body-small">
                            Add your job title or position
                        </p>
                    </div>
                </div>

                <div className="mip-form-row">
                    <div className="mip-form-group">
                        <label htmlFor="organization">Organization *</label>
                        <input
                            type="text"
                            id="organization"
                            value={organization}
                            onChange={(e) => setOrganization(e.target.value)}
                            disabled={!isEditMode}
                            placeholder="Search and select organization"
                        />
                        <p className="body-small">
                            Type to add your organization
                        </p>
                    </div>
                    <div className="mip-form-group">
                        <label htmlFor="duty-location">Duty Location *</label>
                        <div className="mip-form-control-react-select">
                            <Select
                                inputId="duty-location"
                                options={dutyLocationOptions}
                                value={dutyLocationValue}
                                onChange={(option) =>
                                    setDutyLocation(option?.value || '')
                                }
                                isDisabled={!isEditMode}
                                placeholder="Select Duty Station"
                                classNamePrefix="react-select"
                            />
                        </div>
                        <p className="body-small">
                            Your assigned duty station, not your work location
                        </p>
                    </div>
                </div>
            </form>
            <div className="mip-form-actions">
                {isEditMode ? (
                    <>
                        <button
                            className="mip-btn mip-btn-secondary"
                            onClick={handleCancel}
                        >
                            Cancel
                        </button>
                        <button
                            className="mip-btn mip-btn-primary"
                            onClick={handleSave}
                        >
                            Save Changes
                        </button>
                    </>
                ) : (
                    <button
                        className="mip-btn mip-btn-primary"
                        onClick={handleEdit}
                    >
                        Edit Profile
                    </button>
                )}
            </div>
        </div>
    );
}

export default MyInfo;
