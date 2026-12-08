import { Redirect, Tabs } from "expo-router";
import { Text, type ColorValue } from "react-native";

import { useAuth } from "../../src/auth";
import { Loading, useTheme } from "../../src/ui";

const icon = (glyph: string) => ({ color }: { color: ColorValue }) => <Text style={{ color, fontSize: 18 }}>{glyph}</Text>;

export default function TabsLayout() {
  const { ready, user } = useAuth();
  const t = useTheme();
  if (!ready) return <Loading />;
  if (!user) return <Redirect href="/login" />;
  return (
    <Tabs
      screenOptions={{
        headerStyle: { backgroundColor: t.card },
        headerTintColor: t.text,
        tabBarStyle: { backgroundColor: t.card, borderTopColor: t.border },
        tabBarActiveTintColor: t.primary,
        tabBarInactiveTintColor: t.muted,
      }}
    >
      <Tabs.Screen name="lots" options={{ title: "Find parking", tabBarLabel: "Lots", tabBarIcon: icon("P") }} />
      <Tabs.Screen name="reservations" options={{ title: "My reservations", tabBarLabel: "Reservations", tabBarIcon: icon("☰") }} />
      <Tabs.Screen name="profile" options={{ title: "Profile", tabBarIcon: icon("●") }} />
    </Tabs>
  );
}
