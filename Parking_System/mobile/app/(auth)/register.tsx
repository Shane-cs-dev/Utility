import { useState } from "react";
import { KeyboardAvoidingView, Platform, ScrollView, Switch, View } from "react-native";

import { api } from "../../src/api";
import { useAuth } from "../../src/auth";
import { VEHICLE_LABEL } from "../../src/format";
import type { VehicleType } from "../../src/types";
import { Body, Button, Chip, ErrorText, Input, Label, Screen } from "../../src/ui";

const TYPES: VehicleType[] = ["CAR", "MOTORCYCLE", "LARGE"];

export default function Register() {
  const { signIn } = useAuth();
  const [plate, setPlate] = useState("");
  const [vehicleType, setVehicleType] = useState<VehicleType>("CAR");
  const [isEv, setIsEv] = useState(false);
  const [name, setName] = useState("");
  const [phone, setPhone] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function submit() {
    setError(null);
    setLoading(true);
    try {
      const { access_token } = await api.register({ plate, vehicle_type: vehicleType, is_ev: isEv, name, phone, password });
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
        <ScrollView contentContainerStyle={{ padding: 20 }} keyboardShouldPersistTaps="handled">
          <Body muted style={{ marginBottom: 20 }}>
            Your license plate is your account. You'll use it to sign in and the gate uses it to check you in.
          </Body>
          <Input
            label="License plate"
            value={plate}
            onChangeText={(v) => setPlate(v.toUpperCase())}
            autoCapitalize="characters"
            autoCorrect={false}
            placeholder="ABC123"
          />
          <Label>Vehicle type</Label>
          <View style={{ flexDirection: "row", flexWrap: "wrap", marginBottom: 8 }}>
            {TYPES.map((vt) => (
              <Chip key={vt} label={VEHICLE_LABEL[vt]} selected={vehicleType === vt} onPress={() => setVehicleType(vt)} />
            ))}
          </View>
          <View style={{ flexDirection: "row", alignItems: "center", justifyContent: "space-between", marginBottom: 16 }}>
            <Body>Electric vehicle (prefers charger spots)</Body>
            <Switch value={isEv} onValueChange={setIsEv} />
          </View>
          <Input label="Name" value={name} onChangeText={setName} placeholder="Your name" />
          <Input label="Phone" value={phone} onChangeText={setPhone} keyboardType="phone-pad" placeholder="555-123-4567" />
          <Input label="Password" value={password} onChangeText={setPassword} secureTextEntry placeholder="At least 6 characters" />
          <ErrorText message={error} />
          <Button
            title="Create account"
            onPress={submit}
            loading={loading}
            disabled={!plate || !name || !phone || password.length < 6}
          />
        </ScrollView>
      </KeyboardAvoidingView>
    </Screen>
  );
}
