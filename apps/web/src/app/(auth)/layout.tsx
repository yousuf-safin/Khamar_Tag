import { Phone, Screen } from "@/components/layout/Phone";

export default function AuthLayout({ children }: { children: React.ReactNode }) {
  return (
    <Phone>
      <Screen>{children}</Screen>
    </Phone>
  );
}
