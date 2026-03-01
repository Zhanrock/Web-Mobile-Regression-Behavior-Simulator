"""
main.py - CLI for Web/Mobile Regression & Behavior Simulator.

Usage:
    # Run a built-in demo scenario:
    python main.py run --demo

    # Run from a JSON scenario file:
    python main.py run --scenario scenarios/login_test.json

    # Generate script only (no execution):
    python main.py generate --instructions "Navigate to https://example.com. Click #login-btn."
                            --framework selenium --name "Login Test"

    # List available demo scenarios:
    python main.py list
"""

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

from script_generator import (
    TestScript, Framework, parse_instructions,
    generate_selenium_script, generate_playwright_script,
)
from test_runner import TestRunner, SimulatorEngine

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "..", "outputs")

# ---------------------------------------------------------------------------
# Built-in demo scenarios
# ---------------------------------------------------------------------------

DEMO_SCENARIOS = {
    "login": {
        "name": "User Login Flow",
        "description": "End-to-end login regression test",
        "url": "https://example-app.com",
        "framework": "playwright",
        "tags": ["smoke", "auth"],
        "instructions": """
Navigate to https://example-app.com/login
Assert that '#login-form' is visible
Fill '#email' with 'testuser@example.com'
Fill '#password' with 'SecurePass123!'
Click '#login-submit-btn'
Wait for '#dashboard-welcome' to appear
Assert that '#dashboard-welcome' is visible
Take a screenshot
""",
        "baseline_criteria": [
            "Login form is displayed",
            "User can enter credentials",
            "Successful login redirects to dashboard",
        ],
    },
    "checkout": {
        "name": "Shopping Cart Checkout",
        "description": "Regression test for checkout user journey",
        "url": "https://example-shop.com",
        "framework": "selenium",
        "tags": ["regression", "ecommerce"],
        "instructions": """
Navigate to https://example-shop.com/products
Click '.product-card:first-child .add-to-cart'
Assert that '.cart-count' is visible
Navigate to https://example-shop.com/cart
Assert that '.cart-items' is visible
Click '#proceed-to-checkout'
Fill '#card-number' with '4111111111111111'
Fill '#expiry' with '12/26'
Fill '#cvv' with '123'
Click '#place-order-btn'
Assert that '.order-confirmation' is visible
Take a screenshot
""",
        "baseline_criteria": [
            "Products can be added to cart",
            "Cart shows added items",
            "Checkout form accepts payment details",
            "Order confirmation is displayed",
        ],
    },
    "mobile_responsive": {
        "name": "Mobile Responsive Validation",
        "description": "Verify UI consistency on mobile viewport",
        "url": "https://example-app.com",
        "framework": "playwright",
        "tags": ["mobile", "responsive"],
        "instructions": """
Navigate to https://example-app.com
Assert that '.hamburger-menu' is visible
Click '.hamburger-menu'
Assert that '.mobile-nav' is visible
Click '.mobile-nav a:first-child'
Wait for 2 seconds
Take a screenshot
Assert that '.main-content' is visible
""",
        "baseline_criteria": [
            "Hamburger menu visible on mobile",
            "Mobile navigation opens correctly",
            "Content remains accessible on small screens",
        ],
    },
}


def cmd_list(args):
    print("\nAvailable demo scenarios:")
    for key, sc in DEMO_SCENARIOS.items():
        print(f"  {key:25s} - {sc['description']}")


def cmd_run(args):
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    defects_dir = os.path.join(OUTPUT_DIR, "defects")

    if args.demo:
        scenario_key = args.demo if args.demo in DEMO_SCENARIOS else list(DEMO_SCENARIOS.keys())[0]
        sc_data = DEMO_SCENARIOS[scenario_key]
    elif args.scenario:
        with open(args.scenario, encoding="utf-8") as f:
            sc_data = json.load(f)
    else:
        print("[Error] Provide --demo <name> or --scenario <path>")
        return

    framework = Framework(sc_data.get("framework", "selenium"))
    actions   = parse_instructions(sc_data["instructions"])

    script = TestScript(
        name=sc_data["name"],
        description=sc_data["description"],
        url=sc_data["url"],
        framework=framework,
        actions=actions,
        tags=sc_data.get("tags", []),
    )

    # Generate and save test script
    if framework == Framework.PLAYWRIGHT:
        code = generate_playwright_script(script)
        ext  = "playwright"
    else:
        code = generate_selenium_script(script)
        ext  = "selenium"

    safe = script.name.lower().replace(" ", "_")
    script_path = os.path.join(OUTPUT_DIR, f"{safe}_{ext}_test.py")
    with open(script_path, "w") as f:
        f.write(code)
    print(f"[Main] Generated script: {script_path}")

    # Execute with simulator
    engine = SimulatorEngine(baseline_criteria=sc_data.get("baseline_criteria", []))
    runner = TestRunner(engine=engine, output_dir=defects_dir)
    result = runner.run(script)

    # Write full result JSON
    result_path = os.path.join(OUTPUT_DIR, f"{safe}_result.json")
    import dataclasses
    with open(result_path, "w") as f:
        json.dump(dataclasses.asdict(result), f, indent=2)
    print(f"[Main] Result JSON: {result_path}")


def cmd_generate(args):
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    framework = Framework(args.framework)
    actions   = parse_instructions(args.instructions)
    script    = TestScript(
        name=args.name,
        description=args.name,
        url="https://example.com",
        framework=framework,
        actions=actions,
    )
    if framework == Framework.PLAYWRIGHT:
        code = generate_playwright_script(script)
    else:
        code = generate_selenium_script(script)

    print(code)


def main():
    parser = argparse.ArgumentParser(
        description="Web/Mobile Regression & Behavior Simulator"
    )
    sub = parser.add_subparsers(dest="command")

    # list
    sub.add_parser("list", help="List available demo scenarios")

    # run
    run_p = sub.add_parser("run", help="Run a test scenario")
    run_p.add_argument("--demo",     default="login", help="Demo scenario name")
    run_p.add_argument("--scenario", help="Path to scenario JSON file")

    # generate
    gen_p = sub.add_parser("generate", help="Generate a test script from instructions")
    gen_p.add_argument("--instructions", required=True, help="Natural language steps")
    gen_p.add_argument("--framework", choices=["selenium", "playwright"],
                       default="selenium")
    gen_p.add_argument("--name", default="Generated Test")

    args = parser.parse_args()
    if args.command == "list":
        cmd_list(args)
    elif args.command == "run":
        cmd_run(args)
    elif args.command == "generate":
        cmd_generate(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
