# Kuavo选拔任务完成说明

## 理论学习

### 论文阅读

MPC（模型预测控制）： 一种基于模型的在线优化控制方法。其核心思想是在每个控制周期内：根据当前状态，在有限时间范围（Time Horizon）内预测未来系统行为求解一个最优控制问题（OCP），生成最优的状态和输入轨迹只执行第一步的控制指令，然后在下一个周期重新规划。

WBC（全身控制器）： 负责跟踪MPC输出的参考轨迹，将高层运动指令转化为关节扭矩命令。采用分层二次规划Hierarchical QP结构：通过优化广义加速度和接触力，满足多个优先级任务，再反演期望动力学计算关节扭矩，对物理正确性施加比MPC更严格的约束。

论文核心：  
**统一的多接触最优控制问题**： 将机器人的运动（locomotion）和操作（manipulation）任务建模为切换系统（Switched System） ，通过单一约束集描述任何预定义的步态序列或操作时间表。这种对偶性使得同一个规划器可以同时处理"用腿走路"和"用手推门"。  
**增广系统模型**： 将被操纵物体的动力学与机器人的质心动力学和完整运动学进行增广。不同于传统的单刚体模型（SRBD）或无质量肢体假设，该模型通过质心动量矩阵（CMM）捕捉关节速度对基座运动的影响，能够在同一代价函数中编码以机器人为中心或以物体为中心的任务。  
**实时求解能力**： 采用SLQ算法，这是一种连续时间版本的iLQR方法，计算复杂度相对于时间范围是线性的）。配合增广拉格朗日方法处理不等式约束，可在机器人板载计算机上运行。

### RL理论学习

在大二上学期我就已经在学《动手学强化学习》这本书了，到任务发布时刚好学完了DQN和策略梯度算法，但只用gymnasium训练过倒立摆。任务中用到的PPO和SAC也是借助rsl_rl和skrl库实现的，没有从头写算法逻辑。

Actor-Critic：相当于DQN和策略梯度的结合，同时学习价值函数和策略函数。其中Actor负责与环境交互，根据当前状态输出动作。输入一般是实机能够观测到的环境信息，PPO输出为策略得到的均值和独立于策略的标准差，SAC输出为策略得到的均值和的标准差。它的更新目标是最大化期望回报，通常使用 Critic 提供的信号来计算策略梯度;而Critic负责学习状态价值函数V或动作价值函数Q,可以利用TD残差来指导Actor更好地进行更新。

PPO：on-policy算法，直接利用当前与环境交互得到的经验更新，因此训练需要大规模并行环境。通过截断机制限制actor梯度的更新，critic采用MSE来减小预测分值与实际收到的奖励之间的差距。

SAC：off-policy算法，利用经验回放池存储历史数据并反复学习，提高采样效率。采用最大熵目标，在最大化累积奖励的同时，也最大化策略的随机性（熵），critic通过DoubleDQN解决价值过高估计问题。

## 基础任务实现  

在kuavo-ros-opensource仓库的代码基础上，创建了self_control包来实现三个任务。

### 如何使用

完成[readme.md](./kuavo-ros-opensource/readme.md)中编译的环节后，使用mujoco仿真器。  

```bash
source devel/setup.bash # 如果使用docker环境，则使用source devel/setup.zsh
roslaunch self_control self.launch vX # 启动控制器、mpc、wbc、mujoco仿真器
```  

X 为 0,1,2,依次对应：

- 固定速度前进模式。
- 键盘控制模式1（按下时运动，松开时停止，不支持多按键）。
- 键盘控制模式2（按下一次增加对应速度分量，支持多按键）。
- 未提供参数时默认为v2。
  
### 实现方法  

- v0：创建了一个发布者向/cmd_vel话题发送数据，类型是Twist()。
- v1：通过设定时间间隔为0.5s，记录6个按键上次触发时间，大于0.5s时即判断已经弹起，在state中储存按键状态。
- v2：读入键盘输入，增加对应按键的速度分量，每按一次加10%，直到100%。
- 步态切换：在state或速度分量全为0时，切换为stance,否则为walk,通过向话题/humanoid_mpc_gait_change发送对应string实现。

## 任务进阶（rl）

### 如何使用（rl）

```bash
#训练PPO
python scripts/rsl_rl/train.py \
--task Legged-Isaac-Velocity-Flat-Kuavo-S42-v0 \
--num_envs 4096 \
--headless 
```  

```bash
#验证PPO
python scripts/rsl_rl/play.py \
--task Legged-Isaac-Velocity-Flat-Kuavo-S42-Play-v0 \
--num_envs 8 \
--load_run 2026-03-04_23-32-05 \
--checkpoint model_9999.pt
```  

```bash
#训练SAC
./train.sh
```  

```bash
#验证SAC
python scripts/skrl/play_sac.py \
--task Legged-Isaac-Velocity-Flat-Kuavo-S42-Play-v0 \
--num_envs 8 \
--load_run DATE \
--checkpoint MODEL.pt
```

```bash
#日志
tensorboard --logdir logs/rsl_rl/Kuavo/s42/flat/  
tensorboard --logdir logs/skrl_sac/Legged-Isaac-Velocity-Flat-Kuavo-S42-v0/
```

### 奖励函数设计与权重调整

leg_symmetry_reward：基于姿态和速度对双侧对应关节的反向运动做奖励，幅度越相近奖励越大。

standing_still_with_cmd_penalty：训练中出现了机器人收敛到即使有指令时也不动，避免摔倒的次优解，加入有指令时但不动这个惩罚项解决了这个问题。

survival：SAC算法中，模型收敛到了通过快速终结避免其他惩罚项的问题，因此对根据episode_timesteps来分阶段奖励生存时长。

self_feet_air_time：综合了原本项目中的feet_air_time_clip和feet_air_time_positive_biped这两个步态奖励函数。鼓励单足腾空时间落在区间内，并接近上限;大幅惩罚过长的腾空时间（SAC策略收敛到过保持单脚腾空的次优解），并且只在步态交替的时候奖励。

track_lin_vel_xy_exp / track_ang_vel_z_exp / contact_force：权重翻倍。

base_height_drop / falling：增加的两个终止条件，训练中出现倒地机器人长时间未被重置的情况，增加这两个避免大量垃圾数据（尤其是SAC依赖经验回放池）。

### 用SAC算法训练

利用skrl库，在scripts/skrl中实现的SAC算法的模型(model.py)，训练（train_sac.py）和播放(play_sac.py)三个脚本。skrl库在训练参数配置上有些不同于rsl_rl库，模型的配置文件在s42的agent config中（skrl_sac_cfg.py）。大体上模仿了PPO的脚本。

SAC算法在稳定性上依赖alpha的设置，只依赖自动调节不靠谱，目前觉得在0.02左右对策略收敛比较好。一开始存在损失值和Q值爆炸的问题，通过在Actor的隐藏层中加入归一化层解决;之前的策略容易收敛到局部最优解，通过快速让dof达到limits触发终结了避免其余惩罚，通过survival的奖励函数鼓励生存，增加了dof_pos_limits的惩罚权重，目前的策略解决了这个问题。  

### 其余改进思路

换用sac算法是看到了别人用sac+amp做的人形机器人的行走的展示，但没有开源代码。后来了解了一下amp发现需要gmr对开元的数据集lafan1做重定向，需要s42的urdf或xml文件，但网络上没找到，项目中只有usd文件，就放弃了。之后就想看SAC和PPO的对比。

但是SAC没有能够训练出来想要的结果,看了开源的手动实现SAC算法的项目，用的是mujoco和gym自带的humanoid-v5机器人，但是还是没找到我SAC的问题。

## 视觉感知

用yolov8n就用官方推荐的脚本和参数训练出来了结果，性能还行。

![训练性能](cv/runs/detect/door_handle_v1/results.png)

在publisher.py中用ros2的语法写的发布，可以读入图片，发布中心点坐标，并在程序中显示出来。
