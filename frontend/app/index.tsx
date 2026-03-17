import { Redirect } from 'expo-router';

export default function Index() {
  // Redirect to the tab layout which contains our main app
  return <Redirect href="/(tabs)" />;
}
