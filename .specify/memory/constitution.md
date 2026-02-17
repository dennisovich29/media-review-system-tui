# Review System TUI Constitution

## Core Principles

### I. Strict Layered Architecture (NON-NEGOTIABLE)
The system is organized into four mandatory layers — TUI, Service, Repository, and Domain — each with a single responsibility. The TUI layer is presentation-only and contains zero business logic; it renders screens, captures input, and delegates to services. The Service layer orchestrates business rules, enforces invariants, and coordinates domain objects as the sole owner of application logic. The Repository layer handles persistence only (CRUD, queries, transactions) with no business rules or formatting. The Domain layer holds pure entities, value objects, enums, and domain exceptions with no infrastructure dependencies. Clear interface contracts (abstract base classes or protocols) define every boundary. No layer may bypass the one directly below it, and the dependency direction is strictly TUI → Service → Repository → Domain; Domain depends on nothing.

### II. Zero Duplication & DRY (NON-NEGOTIABLE)
All shared logic must be abstracted into reusable functions, base classes, or utility modules. Mandatory reuse of functions and components is enforced; copy-paste code is a constitutional violation. Common patterns such as validation, formatting, and error mapping must live in dedicated utility or base-class modules. If a behavior appears in more than one place, it must be extracted immediately.

### III. Object-Oriented Design & Factory Pattern
Full adherence to OOP principles — encapsulation, abstraction, inheritance, and polymorphism — is required throughout. Centralized object creation is handled via the Factory Design Pattern; no direct instantiation of complex domain objects may occur outside factories. The Open-Closed Principle is enforced: new features must extend behavior through new subclasses or strategies without modifying stable core modules. Composition is favored over inheritance where appropriate, but inheritance is used for genuine "is-a" relationships.

### IV. Decorator-Driven Cross-Cutting Concerns
Decorators are the mandatory mechanism for cross-cutting concerns including logging, validation, caching, performance tracking, and access control. Custom decorators must be created and reused where appropriate to enforce consistency and reduce repetition. All decorators must be reusable, clean, and non-invasive — they wrap behavior without altering core logic signatures. Logging in particular must be standardized and implemented exclusively via decorator or middleware approach; no ad-hoc log calls may be scattered through business code.

### V. Testability & Clean Code
All business logic must be comprehensively and independently testable without the TUI layer. Services and repositories must be injectable via dependency inversion to allow mock and stub substitution in tests. Clean code standards are enforced: readability, maintainability, and explicit type annotations on all public APIs. A consistent error handling strategy applies across all modules — custom domain exceptions are propagated upward, and raw infrastructure errors are never exposed to callers.

### VI. Thread Safety
All shared mutable state must be protected if concurrency is introduced. Repository and cache implementations must be designed thread-safe by default.

### VII. Centralized Configuration
A single `Settings` singleton (or equivalent) manages all application configuration. No magic strings, no hardcoded paths, and no scattered environment-variable reads are permitted anywhere in the codebase.

### VIII. No Circular Dependencies
Module import graphs must form a strict directed acyclic graph (DAG). Any circular dependency is a constitutional breach and must be resolved immediately.

### IX. Interface Contracts
Every layer boundary is defined by an abstract base class or Protocol. Concrete implementations may be swapped freely without affecting any caller, ensuring loose coupling and extensibility.

### X. Unified Error Hierarchy
A unified custom exception hierarchy rooted in a base `AppError` is required. Infrastructure errors must be caught at layer boundaries and re-raised as domain-specific exceptions. Raw infrastructure errors must never leak across layers.

## Quality Gates & Development Workflow

### XI. Test-First Development
Every new feature must include corresponding unit tests. Business logic tests must run without any TUI or database dependency, using mocks and stubs exclusively.

### XII. Type Safety & Documentation
All public functions and classes must have explicit type annotations and docstrings. No untyped public API may be merged.

### XIII. DRY Compliance in Review
No feature may introduce code duplication. All code reviews must verify DRY compliance as a mandatory gate.

### XIV. Scalability-First Decisions
All architectural decisions must favor scalability, maintainability, and extensibility. When in doubt, prefer the option that keeps modules smaller and more composable.

## Governance

This constitution supersedes all ad-hoc decisions and informal conventions. Amendments require documented justification, review, and a migration plan for existing code. All code reviews must verify compliance with every principle above. Complexity must be justified; simplicity is the default and YAGNI applies unless a principle above demands otherwise. Use `guidance.md` for runtime development guidance and tactical decisions that do not rise to constitutional level.

**Version**: 1.0.0 | **Ratified**: 2026-02-16 | **Last Amended**: 2026-02-16
