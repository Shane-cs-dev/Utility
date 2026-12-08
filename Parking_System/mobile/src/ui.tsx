import type { ReactNode } from "react";
import {
  ActivityIndicator,
  Pressable,
  StyleSheet,
  Text,
  TextInput,
  View,
  useColorScheme,
  type TextInputProps,
  type ViewStyle,
} from "react-native";

import type { ReservationStatus } from "./types";

const light = {
  bg: "#f5f6f8", card: "#ffffff", text: "#1c2330", muted: "#677086", border: "#e1e4ea",
  primary: "#2b5fd9", onPrimary: "#ffffff", danger: "#d0453b",
  free: "#2f9e5b", freeBg: "#e5f5eb", booked: "#b07506", bookedBg: "#fdf2d8", busy: "#d0453b", busyBg: "#fbe4e2",
  chip: "#eceef2",
};
const dark: typeof light = {
  bg: "#12151b", card: "#1b2029", text: "#e8ebf1", muted: "#98a1b3", border: "#2c3340",
  primary: "#6d95ff", onPrimary: "#0d1220", danger: "#ff7b72",
  free: "#5cc788", freeBg: "#173322", booked: "#e3b341", bookedBg: "#3a2d10", busy: "#ff7b72", busyBg: "#3d1c1a",
  chip: "#262b35",
};
export type Theme = typeof light;

export function useTheme(): Theme {
  return useColorScheme() === "dark" ? dark : light;
}

export function Screen({ children, style }: { children: ReactNode; style?: ViewStyle }) {
  const t = useTheme();
  return <View style={[{ flex: 1, backgroundColor: t.bg }, style]}>{children}</View>;
}

export function Card({ children, style }: { children: ReactNode; style?: ViewStyle }) {
  const t = useTheme();
  return (
    <View style={[styles.card, { backgroundColor: t.card, borderColor: t.border }, style]}>{children}</View>
  );
}

export function Title({ children }: { children: ReactNode }) {
  const t = useTheme();
  return <Text style={[styles.title, { color: t.text }]}>{children}</Text>;
}

export function Body({ children, muted, style }: { children: ReactNode; muted?: boolean; style?: object }) {
  const t = useTheme();
  return <Text style={[{ color: muted ? t.muted : t.text, fontSize: 15 }, style]}>{children}</Text>;
}

export function Label({ children }: { children: ReactNode }) {
  const t = useTheme();
  return <Text style={[styles.label, { color: t.muted }]}>{children}</Text>;
}

export function Input(props: TextInputProps & { label?: string }) {
  const t = useTheme();
  return (
    <View style={{ marginBottom: 14 }}>
      {props.label ? <Label>{props.label}</Label> : null}
      <TextInput
        placeholderTextColor={t.muted}
        {...props}
        style={[styles.input, { color: t.text, borderColor: t.border, backgroundColor: t.card }, props.style]}
      />
    </View>
  );
}

export function Button({
  title, onPress, loading, variant = "primary", disabled, style,
}: {
  title: string; onPress: () => void; loading?: boolean; variant?: "primary" | "secondary" | "danger";
  disabled?: boolean; style?: ViewStyle;
}) {
  const t = useTheme();
  const bg = variant === "primary" ? t.primary : "transparent";
  const fg = variant === "primary" ? t.onPrimary : variant === "danger" ? t.danger : t.text;
  const border = variant === "primary" ? t.primary : variant === "danger" ? t.danger : t.border;
  return (
    <Pressable
      onPress={onPress}
      disabled={disabled || loading}
      style={({ pressed }) => [
        styles.button,
        { backgroundColor: bg, borderColor: border, opacity: disabled ? 0.5 : pressed ? 0.8 : 1 },
        style,
      ]}
    >
      {loading ? <ActivityIndicator color={fg} /> : <Text style={[styles.buttonText, { color: fg }]}>{title}</Text>}
    </Pressable>
  );
}

export function Chip({ label, selected, onPress }: { label: string; selected?: boolean; onPress: () => void }) {
  const t = useTheme();
  return (
    <Pressable
      onPress={onPress}
      style={[
        styles.chip,
        { backgroundColor: selected ? t.primary : t.chip, borderColor: selected ? t.primary : t.border },
      ]}
    >
      <Text style={{ color: selected ? t.onPrimary : t.text, fontWeight: "600" }}>{label}</Text>
    </Pressable>
  );
}

export function Badge({ status }: { status: ReservationStatus }) {
  const t = useTheme();
  const map: Record<ReservationStatus, [string, string, string]> = {
    CONFIRMED: ["Booked", t.bookedBg, t.booked],
    CHECKED_IN: ["Parked", t.busyBg, t.busy],
    COMPLETED: ["Completed", t.freeBg, t.free],
    CANCELLED: ["Cancelled", t.chip, t.muted],
    EXPIRED: ["Expired", t.chip, t.muted],
  };
  const [label, bg, fg] = map[status];
  return (
    <View style={[styles.badge, { backgroundColor: bg }]}>
      <Text style={{ color: fg, fontWeight: "700", fontSize: 12 }}>{label}</Text>
    </View>
  );
}

export function ErrorText({ message }: { message: string | null }) {
  const t = useTheme();
  if (!message) return null;
  return <Text style={{ color: t.danger, marginBottom: 12 }}>{message}</Text>;
}

export function Loading() {
  const t = useTheme();
  return (
    <View style={{ flex: 1, alignItems: "center", justifyContent: "center", backgroundColor: t.bg }}>
      <ActivityIndicator color={t.primary} />
    </View>
  );
}

const styles = StyleSheet.create({
  card: { borderWidth: StyleSheet.hairlineWidth, borderRadius: 12, padding: 16, marginBottom: 12 },
  title: { fontSize: 22, fontWeight: "700", marginBottom: 8 },
  label: { fontSize: 13, fontWeight: "600", marginBottom: 6, textTransform: "uppercase", letterSpacing: 0.5 },
  input: { borderWidth: 1, borderRadius: 10, paddingHorizontal: 12, paddingVertical: 11, fontSize: 16 },
  button: { borderWidth: 1, borderRadius: 10, paddingVertical: 13, alignItems: "center", justifyContent: "center" },
  buttonText: { fontSize: 16, fontWeight: "600" },
  chip: { borderWidth: 1, borderRadius: 18, paddingHorizontal: 14, paddingVertical: 8, marginRight: 8, marginBottom: 8 },
  badge: { borderRadius: 6, paddingHorizontal: 8, paddingVertical: 3, alignSelf: "flex-start" },
});
