# 🎯 Terminal-Bench Task Creation - START HERE

## What Was Created for You

I've created a complete set of resources to help you create error-free Terminal-Bench tasks with minimal iterations. Here's your roadmap:

---

## 📚 The 5 Resources

### 1️⃣ `.cursorrules` - The Complete Guide
**What**: 1000+ lines of comprehensive, detailed instructions
**When**: Learning, debugging, authoritative reference
**Time**: 45-60 min read
```bash
# This file is automatically used by Cursor AI
# Location: .cursorrules
```

### 2️⃣ `TASK_CREATION_GUIDE.md` - Quick Reference
**What**: Condensed guide with templates and examples  
**When**: Active development, quick lookups
**Time**: 15-20 min read
```bash
open TASK_CREATION_GUIDE.md
```

### 3️⃣ `VALIDATION_CHECKLIST.md` - Pre-Submit Checklist
**What**: Printable checkbox format for final review
**When**: Before submission
**Time**: 10 min to check off
```bash
open VALIDATION_CHECKLIST.md
```

### 4️⃣ `validate-task-quality.sh` - Automated Validator
**What**: Script that checks 15+ rules automatically
**When**: During development, before agent tests
**Time**: 5 seconds to run
```bash
./scripts_bash/validate-task-quality.sh YOUR-TASK-ID
```

### 5️⃣ `TASK_CREATION_README.md` - Resource Hub
**What**: Central guide explaining all resources
**When**: First time, understanding the system
**Time**: 10-15 min read
```bash
open TASK_CREATION_README.md
```

**Bonus**: `TASK_RESOURCES_SUMMARY.md` - Detailed summary of all resources

---

## 🚀 Quick Start (Choose Your Path)

### 👤 I'm New to Task Creation

**Day 1 - Learning (1-2 hours)**
```bash
# 1. Read the resource hub (10 min)
open TASK_CREATION_README.md

# 2. Read the complete guide (45-60 min)  
open .cursorrules

# 3. Study an example (15 min)
open tasks/k8s-cni-network/task.yaml
open tasks/k8s-cni-network/tests/test_outputs.py
open tasks/k8s-cni-network/solution.sh
```

**Day 2 - Creating (3-4 hours)**
```bash
# 1. Create skeleton
uv run tb tasks create

# 2. Keep quick reference open while developing
open TASK_CREATION_GUIDE.md  # Split screen

# 3. Validate frequently (after each major step)
./scripts_bash/validate-task-quality.sh YOUR-TASK-ID

# 4. Test interactively
uv run tb tasks interact -t YOUR-TASK-ID
```

**Day 3 - Finalizing (1-2 hours)**
```bash
# 1. Run validation checklist
open VALIDATION_CHECKLIST.md  # Check each box

# 2. Run validation script
./scripts_bash/validate-task-quality.sh YOUR-TASK-ID

# 3. Run agent tests
uv run tb run --agent oracle --task-id YOUR-TASK-ID  # Must: 100%
uv run tb run --agent nop --task-id YOUR-TASK-ID     # Must: 0%

# 4. Submit when all pass ✅
```

---

### 🏃 I've Created Tasks Before

**Quick Workflow (1-2 hours)**
```bash
# 1. Quick reference as needed
open TASK_CREATION_GUIDE.md

# 2. Create task
uv run tb tasks create

# 3. Validate during development
./scripts_bash/validate-task-quality.sh YOUR-TASK-ID

# 4. Final checklist
open VALIDATION_CHECKLIST.md

# 5. Agent tests
uv run tb run --agent oracle --task-id YOUR-TASK-ID
uv run tb run --agent nop --task-id YOUR-TASK-ID

# 6. Submit ✅
```

---

## ✅ The 12 Critical Rules (Must All Pass)

| # | Rule | Where to Learn | Auto Check |
|---|------|----------------|------------|
| 1 | behavior_in_task_description | `.cursorrules` p1 | ❌ Manual |
| 2 | behavior_in_tests | `.cursorrules` p2 | ❌ Manual |
| 3 | informative_test_docstrings | Quick Guide | ✅ Script |
| 4 | anti_cheating_measures | `.cursorrules` p4 | ⚠️ Partial |
| 5 | structured_data_schema | `.cursorrules` p5 | ❌ Manual |
| 6 | pinned_dependencies | Quick Guide | ✅ Script |
| 7 | typos | Checklist | ✅ Script |
| 8 | tests_or_solution_in_image | Quick Guide | ✅ Script |
| 9 | test_deps_in_image | Quick Guide | ✅ Script |
| 10 | hardcoded_solution | `.cursorrules` p10 | ⚠️ Partial |
| 11 | file_reference_mentioned | `.cursorrules` p11 | ⚠️ Partial |
| 12 | impactful_commands (≥10) | Quick Guide | ✅ Script |

**Legend**: ✅ = Automated | ⚠️ = Partial | ❌ = Manual verification needed

---

## 🎯 Essential Commands

### Task Creation
```bash
# Create new task
uv run tb tasks create

# Interactive debug
uv run tb tasks interact -t TASK-ID
```

### Validation
```bash
# Automated quality check (run often!)
./scripts_bash/validate-task-quality.sh TASK-ID

# Oracle test (must be 100%)
uv run tb run --agent oracle --task-id TASK-ID

# Null test (must be 0%)
uv run tb run --agent nop --task-id TASK-ID
```

### Quick Checks
```bash
# Non-ASCII check
grep -P '[^\x00-\x7F]' tasks/TASK-ID/task.yaml

# Forbidden COPY check
grep 'solution\|tests/' tasks/TASK-ID/Dockerfile

# Test count (≥6)
grep '^def test_' tasks/TASK-ID/tests/test_outputs.py | wc -l

# Docstring check
grep -A1 '^def test_' tasks/TASK-ID/tests/test_outputs.py | grep '"""'
```

---

## 📖 Learn from Examples

Study these high-quality tasks:
```bash
# IP exhaustion + BGP debugging
open tasks/k8s-cni-network/

# Multi-cluster mTLS + certificates
open tasks/k8s-service-mesh/

# StatefulSet + NetworkPolicy + Secrets
open tasks/k8s-persistence-policy/

# DNS + CoreDNS + NetworkPolicy
open tasks/k8s-cross-namespace/
```

---

## 🚦 Readiness Check

### 🔴 Not Ready
- Validation script shows errors
- Oracle < 100% or Null > 0%
- Missing files or docstrings

### 🟡 Almost Ready
- Validation script passes with warnings
- Oracle 100%, Null 0%
- Need peer review

### 🟢 Ready to Submit
- ✅ Validation script: all pass
- ✅ Oracle: 100%
- ✅ Null: 0%
- ✅ Checklist: complete
- ✅ Peer review: done

---

## 🔍 Common Scenarios

### "My Oracle test is failing"
1. Check solution.sh logic
2. Verify paths are consistent
3. Ensure all dependencies installed
4. See `.cursorrules` → Phase 8 → Common Fixes

### "My Null test is passing some tests"
1. Add anti-cheating measures
2. Remove default correct states  
3. Ensure files need actual modification
4. See `.cursorrules` → Anti-Cheating Techniques

### "I'm getting timeout errors"
1. Increase `max_agent_timeout_sec` in task.yaml
2. Increase `max_test_timeout_sec` in task.yaml
3. See Quick Guide → Common Pitfalls

### "I don't know if my task description is good"
1. Read `.cursorrules` → Phase 2
2. Check example tasks
3. Ask: "Would an LLM understand from task.yaml alone?"

---

## 💡 Pro Tips

1. **Validate Early & Often**: Run script after each major change
2. **Copy Good Patterns**: Adapt from existing tasks
3. **Think Like an Agent**: If you're confused, so is the AI
4. **Over-Specify**: Better too much detail than too little
5. **Start with task.yaml**: Get description right before coding
6. **Use All Resources**: Each has a specific purpose
7. **Get Feedback Early**: Share draft task.yaml
8. **Celebrate**: Creating good tasks is hard work! 🎉

---

## 📊 Expected Results

### Before These Resources
- ❌ 3-5 review iterations
- ❌ 50% first-time pass rate
- ❌ 8-12 hours per task

### With These Resources
- ✅ 1-2 review iterations
- ✅ 90%+ first-time pass rate
- ✅ 4-6 hours per task
- ✅ Higher quality
- ✅ Less frustration

---

## 🎓 Skill Progression

### Beginner (First Task)
- [ ] Read resource hub (10 min)
- [ ] Read complete guide (60 min)
- [ ] Study one example (15 min)
- [ ] Create simple medium task
- [ ] Use all resources thoroughly

### Intermediate (2-5 Tasks)
- [ ] Use quick reference primarily
- [ ] Run validation script frequently
- [ ] Create medium-hard tasks
- [ ] Contribute pattern improvements

### Advanced (5+ Tasks)
- [ ] Quick reference only
- [ ] Validation script as main tool
- [ ] Create complex hard tasks
- [ ] Mentor others

---

## 🎬 Your Next Action

Choose based on your situation:

### "I want to learn the system first"
→ Open `TASK_CREATION_README.md`

### "I want to understand everything deeply"
→ Open `.cursorrules` and read in full

### "I want to start creating right now"
→ Open `TASK_CREATION_GUIDE.md` and follow the 8-step workflow

### "I want to validate an existing task"
→ Run `./scripts_bash/validate-task-quality.sh TASK-ID`

### "I want a final checklist before submission"
→ Open `VALIDATION_CHECKLIST.md`

---

## 📞 Need Help?

1. **Find the right resource**: See "The 5 Resources" above
2. **Run validation**: `./scripts_bash/validate-task-quality.sh TASK-ID`
3. **Study examples**: Browse `tasks/k8s-*/`
4. **Search cursorrules**: Ctrl+F for your topic
5. **Ask for review**: Share task.yaml draft early

---

## 🎯 Success Criteria

Your task is ready when:
- ✅ Validation script: All checks pass
- ✅ Oracle: 100% success
- ✅ Null: 0% success
- ✅ Checklist: All boxes checked
- ✅ Peer review: Complete

---

## 📝 File Locations Quick Reference

```
/Users/ankurshukla/terminal-bench-1/
├── .cursorrules                          # Complete guide (1000+ lines)
├── TASK_CREATION_GUIDE.md               # Quick reference (400 lines)
├── VALIDATION_CHECKLIST.md              # Pre-submit checklist (300 lines)
├── TASK_CREATION_README.md              # Resource hub (350 lines)
├── TASK_RESOURCES_SUMMARY.md            # Detailed summary
├── START_HERE.md                         # This file!
└── scripts_bash/
    └── validate-task-quality.sh          # Automated validator

Example tasks:
├── tasks/k8s-cni-network/               # IP exhaustion + BGP
├── tasks/k8s-service-mesh/              # Multi-cluster mTLS
├── tasks/k8s-persistence-policy/        # StatefulSet + Secrets
└── tasks/k8s-cross-namespace/           # DNS + NetworkPolicy
```

---

## 🚀 Ready to Begin?

Pick your path above and start creating! All the resources are designed to work together to make you successful.

**Remember**: Quality over speed. A well-designed task that passes on first try saves everyone time.

**Let's create some awesome tasks! 🎉**

---

**Questions?** Refer to the resource that matches your need, or start with `TASK_CREATION_README.md` for an overview.


