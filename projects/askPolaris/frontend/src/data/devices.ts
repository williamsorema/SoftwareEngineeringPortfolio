import { BackendDevice } from '../api/devices';
import { UserDevice } from '../api/devices';

export interface Device {
    id: string;
    name: string;
    description: string;
    type: 'Laptop' | 'Desktop' | 'Phone' | 'Tablet';
    imageName: string;
    displayOrder?: number;
    serialNumber?: string;
    assignedDate?: string;
    notes?: string;
    userInventoryId?: number;
}

// Keep the existing hardcoded devices for image mapping
const deviceImageMapping: Device[] = [
    // Desktops & Laptops
    {
        id: 'hp_elitebook_645_g10',
        name: 'HP',
        description: 'Laptop Elitebook 645 G10',
        type: 'Laptop',
        imageName: 'hp_laptop_elitebook_645_g10.png',
    },
    {
        id: 'hp_elitebook_x360_830_g6',
        name: 'HP',
        description: 'Laptop Elitebook X360 830 G6',
        type: 'Laptop',
        imageName: 'hp_laptop_elitebook_x360_830_g6.png',
    },
    {
        id: 'hp_elitebook_830_g7',
        name: 'HP',
        description: 'Laptop Elitebook 830 G7',
        type: 'Laptop',
        imageName: 'hp_laptop_elitebook_830_g7.png',
    },
    {
        id: 'apple_macbook_pro_m4_16',
        name: 'Apple',
        description: 'Laptop MacBook Pro M4 16"',
        type: 'Laptop',
        imageName: 'apple_macbook_pro_m4_16.png',
    },
    {
        id: 'hp_pro_mini_400_g9',
        name: 'HP',
        description: 'Desktop Pro Mini 400 G9',
        type: 'Desktop',
        imageName: 'hp_desktop_pro_mini_400_g9.png',
    },
    {
        id: 'hp_z240',
        name: 'HP',
        description: 'Desktop HP Z240',
        type: 'Desktop',
        imageName: 'hp_desktop_hp_z240.png',
    },

    // Mobile Devices (simplified based on general list, specific models from image used where matching)
    {
        id: 'apple_iphone_12_pro_max',
        name: 'Apple',
        description: 'Phone iPhone 12 Pro Max',
        type: 'Phone',
        imageName: 'apple_phone_iphone_12_pro_max.png',
    },
    {
        id: 'apple_iphone_12_pro',
        name: 'Apple',
        description: 'Phone iPhone 12 Pro',
        type: 'Phone',
        imageName: 'apple_phone_iphone_12_pro.png',
    },
    {
        id: 'apple_iphone_13_pro',
        name: 'Apple',
        description: 'Phone iPhone 13 Pro',
        type: 'Phone',
        imageName: 'apple_phone_iphone_13_pro.png',
    },
    {
        id: 'apple_iphone_13_pro_max',
        name: 'Apple',
        description: 'Phone iPhone 13 Pro Max',
        type: 'Phone',
        imageName: 'apple_phone_iphone_13_pro_max.png',
    },
    {
        id: 'apple_iphone_14_pro',
        name: 'Apple',
        description: 'Phone iPhone 14 Pro',
        type: 'Phone',
        imageName: 'apple_phone_iphone_14_pro.png',
    },
    {
        id: 'apple_iphone_14_pro_max',
        name: 'Apple',
        description: 'Phone iPhone 14 Pro Max',
        type: 'Phone',
        imageName: 'apple_phone_iphone_14_pro_max.png',
    },
    {
        id: 'apple_iphone_15_pro',
        name: 'Apple',
        description: 'Phone iPhone 15 Pro',
        type: 'Phone',
        imageName: 'apple_phone_iphone_15_pro.png',
    },
    {
        id: 'apple_iphone_15_pro_max',
        name: 'Apple',
        description: 'Phone iPhone 15 Pro Max',
        type: 'Phone',
        imageName: 'apple_phone_iphone_15_pro_max.png',
    },
    {
        id: 'apple_ipad_pro_11_m1',
        name: 'Apple',
        description: 'Tablet iPad Pro 11 M1',
        type: 'Tablet',
        imageName: 'apple_ipad_pro_11_m1.png',
    },
    {
        id: 'apple_ipad_pro_12_9_m1',
        name: 'Apple',
        description: 'Tablet iPad Pro 12.9 M1',
        type: 'Tablet',
        imageName: 'apple_ipad_pro_12_9_m1.png',
    },
    {
        id: 'apple_ipad_pro_11_m2',
        name: 'Apple',
        description: 'Tablet iPad Pro 11 M2',
        type: 'Tablet',
        imageName: 'apple_ipad_pro_11_m2.png',
    },
    {
        id: 'apple_ipad_pro_12_9_m2',
        name: 'Apple',
        description: 'Tablet iPad Pro 12.9 M2',
        type: 'Tablet',
        imageName: 'apple_ipad_pro_12_9_m2.png',
    },
    {
        id: 'apple_ipad_pro_11_m4',
        name: 'Apple',
        description: 'Tablet iPad Pro 11 M4',
        type: 'Tablet',
        imageName: 'apple_ipad_pro_11_m4.png',
    },
    {
        id: 'apple_ipad_pro_12_9_m4',
        name: 'Apple',
        description: 'Tablet iPad Pro 12.9 M4',
        type: 'Tablet',
        imageName: 'apple_ipad_pro_12_9_m4.png',
    },
];

// Function to normalize text for comparison (removes special chars, spaces, makes lowercase)
const normalizeText = (text: string): string => {
    return text.toLowerCase().replace(/[^a-z0-9]/g, '');
};

// Function to extract key identifying features from device name
const extractDeviceFeatures = (displayName: string) => {
    const normalized = displayName.toLowerCase();

    // Extract brand
    let brand = '';
    if (normalized.includes('hp')) brand = 'hp';
    else if (normalized.includes('apple')) brand = 'apple';

    // Extract device type keywords
    const isLaptop =
        normalized.includes('laptop') ||
        normalized.includes('elitebook') ||
        normalized.includes('macbook');
    const isDesktop =
        normalized.includes('desktop') ||
        normalized.includes('mini') ||
        normalized.includes('z240');
    const isPhone =
        normalized.includes('iphone') || normalized.includes('phone');
    const isTablet =
        normalized.includes('ipad') || normalized.includes('tablet');

    // Extract model numbers and specifications
    const features = [];

    // For HP laptops
    if (normalized.includes('elitebook')) {
        if (normalized.includes('645') && normalized.includes('g10'))
            features.push('645g10');
        if (normalized.includes('830') && normalized.includes('g7'))
            features.push('830g7');
        if (
            normalized.includes('830') &&
            normalized.includes('g6') &&
            normalized.includes('x360')
        )
            features.push('x360830g6');
    }

    // For HP desktops
    if (
        normalized.includes('pro') &&
        normalized.includes('mini') &&
        normalized.includes('400')
    )
        features.push('promini400');
    if (normalized.includes('z240')) features.push('z240');

    // For Apple devices
    if (normalized.includes('macbook') && normalized.includes('m4'))
        features.push('macbookm4');
    if (normalized.includes('iphone')) {
        if (
            normalized.includes('12') &&
            normalized.includes('pro') &&
            normalized.includes('max')
        )
            features.push('iphone12promax');
        else if (normalized.includes('12') && normalized.includes('pro'))
            features.push('iphone12pro');
        else if (
            normalized.includes('13') &&
            normalized.includes('pro') &&
            normalized.includes('max')
        )
            features.push('iphone13promax');
        else if (normalized.includes('13') && normalized.includes('pro'))
            features.push('iphone13pro');
        else if (
            normalized.includes('14') &&
            normalized.includes('pro') &&
            normalized.includes('max')
        )
            features.push('iphone14promax');
        else if (normalized.includes('14') && normalized.includes('pro'))
            features.push('iphone14pro');
        else if (
            normalized.includes('15') &&
            normalized.includes('pro') &&
            normalized.includes('max')
        )
            features.push('iphone15promax');
        else if (normalized.includes('15') && normalized.includes('pro'))
            features.push('iphone15pro');
    }
    if (normalized.includes('ipad')) {
        const hasM1 = normalized.includes('m1');
        const hasM2 = normalized.includes('m2');
        const hasM4 = normalized.includes('m4');
        const has11 = normalized.includes('11');
        const has129 =
            normalized.includes('12.9') || normalized.includes('129');

        if (has11 && hasM1) features.push('ipad11m1');
        else if (has129 && hasM1) features.push('ipad129m1');
        else if (has11 && hasM2) features.push('ipad11m2');
        else if (has129 && hasM2) features.push('ipad129m2');
        else if (has11 && hasM4) features.push('ipad11m4');
        else if (has129 && hasM4) features.push('ipad129m4');
    }

    return { brand, isLaptop, isDesktop, isPhone, isTablet, features };
};

// Function to extract brand name from display name
const extractBrandName = (displayName: string): string => {
    if (displayName.toLowerCase().includes('hp')) return 'HP';
    if (displayName.toLowerCase().includes('apple')) return 'Apple';
    return 'Unknown';
};

// Function to map backend devices to frontend format with images
export const mapBackendDevicesToFrontend = (
    backendDevices: BackendDevice[]
): Device[] => {
    const mappedDevices = backendDevices.map((backendDevice) => {
        // Extract features from backend device name
        const backendFeatures = extractDeviceFeatures(
            backendDevice.displayName
        );

        // Find matching device from hardcoded mapping based on features
        const matchingDevice = deviceImageMapping.find((device) => {
            // Extract features from description and brand from name field
            const deviceFeatures = extractDeviceFeatures(device.description);
            const deviceBrand = device.name.toLowerCase(); // Use name field for brand

            // Must match brand and device type
            if (backendFeatures.brand !== deviceBrand) return false;
            if (backendFeatures.isLaptop !== deviceFeatures.isLaptop)
                return false;
            if (backendFeatures.isDesktop !== deviceFeatures.isDesktop)
                return false;
            if (backendFeatures.isPhone !== deviceFeatures.isPhone)
                return false;
            if (backendFeatures.isTablet !== deviceFeatures.isTablet)
                return false;

            // Check for overlapping features
            const hasCommonFeatures = backendFeatures.features.some((feature) =>
                deviceFeatures.features.includes(feature)
            );

            return hasCommonFeatures;
        });

        // If exact match found, use it with backend ID
        if (matchingDevice) {
            return {
                id: backendDevice.deviceId.toString(),
                name: matchingDevice.name,
                description: backendDevice.displayName,
                type: matchingDevice.type, // Use the type from the matching device
                imageName: matchingDevice.imageName,
                displayOrder: backendDevice.displayOrder,
            };
        }

        // If no exact match, determine type from category and display name
        const categoryLower = backendDevice.category.toLowerCase();
        const displayNameLower = backendDevice.displayName.toLowerCase();
        let defaultImage = '';
        let deviceType: 'Laptop' | 'Desktop' | 'Phone' | 'Tablet' = 'Desktop';

        // Map backend categories to frontend types
        if (
            categoryLower.includes('laptop') ||
            displayNameLower.includes('laptop')
        ) {
            deviceType = 'Laptop';
            defaultImage = 'hp_laptop_elitebook_645_g10.png';
        } else if (
            categoryLower.includes('desktop') ||
            displayNameLower.includes('desktop')
        ) {
            deviceType = 'Desktop';
            defaultImage = 'hp_desktop_pro_mini_400_g9.png';
        } else if (categoryLower.includes('mobile')) {
            // Mobile category can be either phone or tablet, determine from display name
            if (
                displayNameLower.includes('ipad') ||
                displayNameLower.includes('tablet')
            ) {
                deviceType = 'Tablet';
                defaultImage = 'apple_ipad_pro_11_m4.png';
            } else if (
                displayNameLower.includes('iphone') ||
                displayNameLower.includes('phone')
            ) {
                deviceType = 'Phone';
                defaultImage = 'apple_phone_iphone_15_pro.png';
            } else {
                // Default mobile to phone if unclear
                deviceType = 'Phone';
                defaultImage = 'apple_phone_iphone_15_pro.png';
            }
        } else if (
            categoryLower.includes('phone') ||
            displayNameLower.includes('iphone') ||
            displayNameLower.includes('phone')
        ) {
            deviceType = 'Phone';
            defaultImage = 'apple_phone_iphone_15_pro.png';
        } else if (
            categoryLower.includes('tablet') ||
            displayNameLower.includes('ipad') ||
            displayNameLower.includes('tablet')
        ) {
            deviceType = 'Tablet';
            defaultImage = 'apple_ipad_pro_11_m4.png';
        }

        return {
            id: backendDevice.deviceId.toString(),
            name: extractBrandName(backendDevice.displayName),
            description: backendDevice.displayName,
            type: deviceType,
            imageName: defaultImage,
            displayOrder: backendDevice.displayOrder,
        };
    });

    // Return devices in the order they came from backend (already sorted by displayOrder)
    return mappedDevices;
};

// Function to map user devices to frontend format with images and user-specific data
export const mapUserDevicesToFrontend = (
    userDevices: UserDevice[]
): Device[] => {
    const mappedDevices = userDevices.map((userDevice) => {
        // Extract features from user device name
        const deviceFeatures = extractDeviceFeatures(userDevice.displayName);

        // Find matching device from hardcoded mapping based on features
        const matchingDevice = deviceImageMapping.find((device) => {
            // Extract features from description and brand from name field
            const mappingFeatures = extractDeviceFeatures(device.description);
            const deviceBrand = device.name.toLowerCase(); // Use name field for brand

            // Must match brand and device type
            if (deviceFeatures.brand !== deviceBrand) return false;
            if (deviceFeatures.isLaptop !== mappingFeatures.isLaptop)
                return false;
            if (deviceFeatures.isDesktop !== mappingFeatures.isDesktop)
                return false;
            if (deviceFeatures.isPhone !== mappingFeatures.isPhone)
                return false;
            if (deviceFeatures.isTablet !== mappingFeatures.isTablet)
                return false;

            // Check for overlapping features
            const hasCommonFeatures = deviceFeatures.features.some((feature) =>
                mappingFeatures.features.includes(feature)
            );

            return hasCommonFeatures;
        });

        // If exact match found, use it with user device data
        if (matchingDevice) {
            return {
                id: userDevice.deviceId.toString(),
                name: matchingDevice.name,
                description: userDevice.displayName,
                type: matchingDevice.type,
                imageName: matchingDevice.imageName,
                serialNumber: userDevice.serialNumber,
                assignedDate: userDevice.assignedDate,
                notes: userDevice.notes,
                userInventoryId: userDevice.userInventoryId,
            };
        }

        // If no exact match, determine type from category and display name
        const categoryLower = userDevice.category.toLowerCase();
        const displayNameLower = userDevice.displayName.toLowerCase();
        let defaultImage = '';
        let deviceType: 'Laptop' | 'Desktop' | 'Phone' | 'Tablet' = 'Desktop';

        // Map backend categories to frontend types
        if (
            categoryLower.includes('laptop') ||
            displayNameLower.includes('laptop')
        ) {
            deviceType = 'Laptop';
            defaultImage = 'hp_laptop_elitebook_645_g10.png';
        } else if (
            categoryLower.includes('desktop') ||
            displayNameLower.includes('desktop')
        ) {
            deviceType = 'Desktop';
            defaultImage = 'hp_desktop_pro_mini_400_g9.png';
        } else if (categoryLower.includes('mobile')) {
            // Mobile category can be either phone or tablet, determine from display name
            if (
                displayNameLower.includes('ipad') ||
                displayNameLower.includes('tablet')
            ) {
                deviceType = 'Tablet';
                defaultImage = 'apple_ipad_pro_11_m4.png';
            } else if (
                displayNameLower.includes('iphone') ||
                displayNameLower.includes('phone')
            ) {
                deviceType = 'Phone';
                defaultImage = 'apple_phone_iphone_15_pro.png';
            } else {
                // Default mobile to phone if unclear
                deviceType = 'Phone';
                defaultImage = 'apple_phone_iphone_15_pro.png';
            }
        } else if (
            categoryLower.includes('phone') ||
            displayNameLower.includes('iphone') ||
            displayNameLower.includes('phone')
        ) {
            deviceType = 'Phone';
            defaultImage = 'apple_phone_iphone_15_pro.png';
        } else if (
            categoryLower.includes('tablet') ||
            displayNameLower.includes('ipad') ||
            displayNameLower.includes('tablet')
        ) {
            deviceType = 'Tablet';
            defaultImage = 'apple_ipad_pro_11_m4.png';
        }

        return {
            id: userDevice.deviceId.toString(),
            name: extractBrandName(userDevice.displayName),
            description: userDevice.displayName,
            type: deviceType,
            imageName: defaultImage,
            serialNumber: userDevice.serialNumber,
            assignedDate: userDevice.assignedDate,
            notes: userDevice.notes,
            userInventoryId: userDevice.userInventoryId,
        };
    });

    return mappedDevices;
};

// Keep the original hardcoded devices for backward compatibility
export const devices: Device[] = deviceImageMapping;

export const DESKTOPS_LAPTOPS_TAB_KEY = 'desktopsLaptops';
export const MOBILE_DEVICES_TAB_KEY = 'mobileDevices';

export const TAB_CONFIG = [
    {
        key: DESKTOPS_LAPTOPS_TAB_KEY,
        label: 'Desktops & Laptops',
        types: ['Desktop', 'Laptop'],
    },
    {
        key: MOBILE_DEVICES_TAB_KEY,
        label: 'Mobile Devices',
        types: ['Phone', 'Tablet'],
    },
];

// Helper function to get image path - assuming images are in public/assets/images/devices
// For now, this will just return a placeholder string, but can be adapted
// if you have actual images.
export const getDeviceImagePath = (imageName: string): string => {
    // For images in the src directory, Vite needs to process them.
    // We use new URL(relativePath, import.meta.url).href to get the correct path.
    // The relative path is from devices.ts to the actual image location.
    try {
        return new URL(`../assets/images/devices/${imageName}`, import.meta.url)
            .href;
    } catch (error) {
        console.error(`Error generating image path for ${imageName}:`, error);
        return ''; // Return an empty string or a placeholder path in case of error
    }
};
