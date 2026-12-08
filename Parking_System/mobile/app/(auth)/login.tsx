import { Link } from "expo-router";
import { useState } from "react";
import { KeyboardAvoidingView, Platform, ScrollView } from "react-native";

import { api } from "../../src/api";
import { useAuth } from "../../src/auth";
import { Body, Button, ErrorText, Input, Screen, Title, useTheme } from "../../src/ui";

export default function Login() {
  const { signIn } = useAuth();
  const t = useTheme();
  const [plate, setPlate] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function submit() {
    setError(null);
    setLoading(true);
    try {
      const { access_token } = await api.login(plate, password);
      await signIn(access_token);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <Screen>
      <KeyboardAvoidingView style={{ flex: 1 }} behavior={Platform.OS === "ios" ? "padding" : undefined}>
        <ScrollView contentContainerStyle={{ padding: 20, paddingTop: 40 }} keyboardShouldPersistTaps="handled">
          <Title>Welcome back</Title>
          <Body muted style={{ marginBottom: 24 }}>Sign in with your license plate.</Body>
          <Input
            label="License plate"
            value={plate}
            onChangeText={(v) => setPlate(v.toUpperCase())}
            autoCapitalize="characters"
            autoCorrect={false}
            placeholder="ABC123"
          />
          <Input label="Password" value={password} onChangeText={setPassword} secureTextEntry placeholder="••••••" />
          <ErrorText message={error} />
          <Button title="Sign in" onPress={submit} loading={loading} disabled={!plate || !password} />
          <Link href="/register" style={{ marginTop: 20, textAlign: "center", color: t.primary, fontSize: 15 }}>
            New here? Register your plate
          </Link>
        </ScrollView>
      </KeyboardAvoidingView>
    </Screen>
  );
}
