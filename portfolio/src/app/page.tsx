import { About } from "@/components/About";
import { Demo } from "@/components/Demo";
import { Footer } from "@/components/Footer";
import { Guarantee } from "@/components/Guarantee";
import { Hero } from "@/components/Hero";
import { HowItWorks } from "@/components/HowItWorks";
import { Install } from "@/components/Install";
import { Nav } from "@/components/Nav";
import { Pricing } from "@/components/Pricing";
import { Problem } from "@/components/Problem";
import { StatusWidget } from "@/components/StatusWidget";
import { TechStack } from "@/components/TechStack";

export default function Home() {
  return (
    <>
      <Nav />
      <main>
        <Hero />
        <Problem />
        <HowItWorks />
        <Guarantee />
        <Demo />
        <TechStack />
        <Install />
        <Pricing />
        <About />
      </main>
      <Footer />
      <StatusWidget />
    </>
  );
}
