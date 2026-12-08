import { Redirect, Stack } from "expo-router";

import { useAuth } from "../../src/auth";
import { Loading, useTheme } from "../../src/ui";

export default function AuthLayout() {
  const { ready, user } = useAuth();
  const t = useTheme();
  if (!ready) return <Loading />;
  if (user) return <Redirect href="/lots" />;
  return (
    <Stack screenOptions={{ headerStyle: { backgroundColor: t.card }, headerTintColor: t.text, contentStyle: { backgroundColor: t.bg } }}>
      <Stack.Screen name="login" options={{ title: "Sign in" }} />
      <Stack.Screen name="register" options={{ title: "Create account" }} />
    </Stack>
  );
}
