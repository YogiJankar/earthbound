import type { CapacitorConfig } from '@capacitor/cli';

const config: CapacitorConfig = {
  appId: 'com.earthbound.playground',
  appName: 'EARTHBOUND',
  webDir: '../frontend/dist',
  server: {
    androidScheme: 'https',
  },
  plugins: {
    SplashScreen: {
      launchShowDuration: 1800,
      backgroundColor: '#030712',
      showSpinner: false,
    },
  },
};

export default config;
