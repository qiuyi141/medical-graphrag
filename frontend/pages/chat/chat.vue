<template>
	<view class="container">
		<!-- 顶部导航条 -->
		<view class="header">
			<view class="menu-icon" @tap="toggle('left')">
				<image src="/static/menu.png" class="icon" mode="widthFix"></image>
			</view>
			<text class="title">医疗助手</text>
			<view class="add-icon" @tap="createNewChat">
				<image src="/static/add.png" class="icon" mode="widthFix"></image>
			</view>
		</view>
		
		<!-- 聊天对话内容 -->
		<scroll-view class="chat-container" v-if="chatlist.length > 0" scroll-y="true" :scroll-top="scrollTop"
			:scroll-with-animation="false">
			<view id="scroll-content">
				<view class="temp"></view>
				<template v-for="(msg, index) in chatlist" :key="index">
					<!-- 用户信息显示 -->
					<view class="chat-item user" v-if="msg.role == 'user'">
						<view class="user-msg">
							<view class="img" v-if="msg.file_url">
								<image :src="BASE_URL+msg.file_url" mode="widthFix"
									@tap="previewImg(BASE_URL+ msg.file_url)"></image>
							</view>
							<text class="msg-text">{{msg.content}}</text>
						</view>
					</view>
					<!-- 流式输出完毕后再显示内容 -->
					<view class="chat-item assistant" v-if="msg.role == 'assistant'">
						<image class="avatar" src="/static/logo.png" mode=""></image>
						<view class="assistant-msg">
							<zero-markdown-view :markdown="msg.content" :aiMode='true'></zero-markdown-view>
						</view>
					</view>
				</template>
				
				<!-- 先显示AI的流式输出 -->
				<view class="chat-item assistant" v-if="isStreaming">
					<image class="avatar" src="/static/logo.png"></image>
					<view class="assistant-msg">
						<text class="streaming-text">{{streamingContent}}</text>
					</view>
				</view>
				<view class="temp1"></view>
			</view>
		</scroll-view>

		<view class="main" v-else>
			<!-- 当chatlist为空列表时，显示默认界面 -->
			<view class="logo">
				<image src="/static/logo.png" class="logo-img" mode="widthFix"></image>
			</view>
			<view class="hi">你好，我是你的AI助手</view>
			<view class="desc">
				为你分析饮食营养与疾病风险，开启联网搜索获取更新的知识
				<view class="goal-tip">
					<text class="tag">💡 贴士</text> 设置健康目标，建议更精准
				</view>
			</view>
		</view>

		<view class="footer">
			<!-- 选中图片时的预览 -->
			<view class="upload-preview-wrapper" v-if="tempImagePath">
				<view class="preview-container">
					<image :src="tempImagePath" mode="aspectFill" @tap="previewImg(tempImagePath)"></image>
					<view class="delete-icon" @tap="clearImage">
						<text>×</text>
					</view>
				</view>
			</view>
			
			<!-- 输入框 -->
			<textarea class="input" v-model="query" auto-height fixed :maxlength="-1" :cursor-spacing="20"
				placeholder="给AI发送消息" placeholder-class="placeholder" />

			<view class="actions">
				<!-- 输出框下的其他设置键 -->
				<view class="action-btn" @tap="deepthinks" :class="deepthink == 1 ? 'websearch' : ''">
					<image src="/static/deepthink.png" class="action-icon" mode="widthFix"></image>
					<text>深度思考</text>
				</view>
				<view class="action-btn" @tap="websearch" :class="web == 1 ? 'websearch' : ''">
					<image src="/static/search.png" class="action-icon" mode="widthFix"></image>
					<text>联网搜索</text>
				</view>
				<view class="action-btn" @tap="uploadFile">
					<image src="/static/plus.png" class="action-icon" mode="widthFix"></image>
				</view>
				<view class="send-btn" @tap="sendMsg">
					<image src="/static/send.png" class="send-icon" mode="widthFix"></image>
				</view>
			</view>
		</view>
	</view>
	
	<!-- 弹出窗设置：使用uni-popup组件 -->
	<uni-popup ref="popup" background-color="#fff" @change="change">
		<view class="popup-content" :class="{ 'popup-height': type === 'left' || type === 'right' }">
			<view class="popup-header">
				<text class="title">历史聊天记录</text>
			</view>
			<scroll-view scroll-y="true" class="popup-scroll-view">
				<view class="history-list">
					<view v-for="topic in historylist" :key="topic.topicid" class="history-item"
						@tap="selectHistory(topic.topicid)" @longpress="delTopic((topic.topicid))">
						<text>{{topic.title}}</text>
					</view>
					<view v-if="historylist.length === 0" class="empty-tip">暂无记录</view>
				</view>
			</scroll-view>
			<view class="popup-footer">
				<text>设置</text>
			</view>
		</view>
	</uni-popup>
</template>

<script>
	import {
		BASE_URL
	} from '@/common/config.js';
	// 使用pinia方法暂存，确保使用其他网页时打断AI回答
	import {
		useChatStore
	} from '@/stores/chat.js'; // 1. 导入你的 store
	import {
		mapState,
		mapActions
	} from 'pinia'; // 2. 导入辅助函数
	export default {
		data() {
			return {
				query: '',
				file_url: '', // 用于发送给后端的路径
				tempImagePath: '', // 用于前端预览的临时路径
				BASE_URL: BASE_URL,
				// 0代码没有选择，1代码选择
				web: 0,
				// 同理设置深度思考模式
				deepthink: 0,
				scrollTop: 0, // 核心：滚动条位置
				type: 'left'
			}
		},
		computed: {
			// 映射 Store 中的状态，为只读状态
			...mapState(useChatStore, ['chatlist', 'streamingContent', 'isStreaming', 'topicid', 'historylist'])
		},
		created() {
			// 监听流式输出，自动触底
			uni.$on('on-ai-streaming', () => {
				this.scrollToBottom();
			});
		},
		onShow() {
			// onShow切回页面时执行，确保滚动到最新位置
			this.scrollToBottom();
		},
		methods: {
			...mapActions(useChatStore, ['sendMsgAction', 'resetChatAction']),
			scrollToBottom() {
				// 异步回调工具：就能确保大模型流式输出时滚动到底部
				this.$nextTick(() => {
					// 持续赋值极大值，迫使滚动条保持在最底端
					setTimeout(() => {
						this.scrollTop = this.scrollTop === 999999 ? 999998 : 999999;
					}, 20);
				});
			},

			change(e) {
				console.log('当前模式：' + e.type + ',状态：' + e.show);
			},
			// 长按删除主题
			delTopic(topic_id) {
				// 震动反馈
				uni.vibrateShort();
				// 长按是的提示框
				uni.showModal({
					title: '提示',
					content: '确定要删除这段历史对话吗？',
					confirmColor: '#ff4d4f', // 确认按钮颜色设为红色
					success: (res) => {
						if (res.confirm) {
							this.executeDelete(topic_id);
						}
					}
				});
			},

			// 真正执行删除对应主题请求
			executeDelete(topic_id) {
				uni.request({
					url: BASE_URL + '/api/delete_topic/',
					method: 'POST',
					// 后端设置了token验证，请求头就需要Authorization
					header: {
						'content-type': 'application/json',
						'Authorization': 'Bearer ' + uni.getStorageSync('userToken')
					},
					data: {
						topic_id: topic_id
					},
					success: (res) => {
						if (res.data.status === 'success') {
							uni.showToast({
								title: '删除成功',
								icon: 'success'
							});

							// --- 完善点 1：通过 Store 实例修改数据，避免只读报错 ---
							const chatStore = useChatStore();
							chatStore.historylist = chatStore.historylist.filter(item => item.topicid !==
								topic_id);

							// 如果删除的是当前正在对话的主题，则清空聊天界面
							if (this.topicid === topic_id) {
								chatStore.chatlist = [];
								chatStore.topicid = 0;
							}
						} else {
							uni.showToast({
								title: '删除失败',
								icon: 'none'
							});
						}
					}
				});
			},
			// 选择对应主题消息内容
			selectHistory(topic_id) {
				uni.request({
					url: BASE_URL + '/api/detail/',
					method: 'POST',
					header: {
						'content-type': 'application/json',
						'Authorization': 'Bearer ' + uni.getStorageSync('userToken')
					},
					data: {
						topic_id: topic_id
					},
					success: (res) => {
						console.log('历史对话聊天记录', res.data);

						// --- 完善点 2：通过 Store 实例同步聊天记录 ---
						const chatStore = useChatStore();
						chatStore.chatlist = res.data.messages;
						chatStore.topicid = topic_id; // 将当前的主题ID更改

						// 获取消息内容后关闭弹出窗
						this.$refs.popup.close();
						// 加载历史后自动滚动到底部
						this.scrollToBottom();
					}
				});
			},
			// 打印主题消息
			toggle(type) {
				this.type = type;
				this.$refs.popup.open(type);
				// 防止重复请求
				// if (this.historylist.length > 0) return;
				// 用来验证用户是否登录
				const userToken = uni.getStorageSync('userToken');
				if (!userToken) {
					uni.showToast({
						title: '请先登录',
						icon: 'none'
					});
					return;
				}
				uni.request({
					url: BASE_URL + '/api/history/',
					method: 'GET',
					header: {
						'content-type': 'application/x-www-form-urlencoded',
						'Authorization': 'Bearer ' + uni.getStorageSync('userToken')
					},
					data: {},
					success: (res) => {
						console.log('历史对话', res.data);
						// 通过映射过来的 action 或者直接操作 store:状态是只读
						const chatStore = useChatStore();
						chatStore.historylist = res.data.historylist;
					}
				});
			},
			// 上传图像文件
			uploadFile() {
				uni.chooseImage({
					count: 1,
					success: (chooseImageRes) => {
						const tempFilePaths = chooseImageRes.tempFilePaths;
						// 1. 立即显示预览图
						this.tempImagePath = chooseImageRes.tempFilePaths[0];
						// 2. 调用真正的上传接口
						uni.uploadFile({
							url: BASE_URL + '/api/upload/',
							filePath: tempFilePaths[0],
							header: {
								// 'content-type': 'application/x-www-form-urlencoded',
								'Authorization': 'Bearer ' + uni.getStorageSync('userToken')
							},
							name: 'file1',
							success: (res) => {
								const data = JSON.parse(res.data)
								this.file_url = data.file_url
								console.log('图片上传成功:', this.file_url)
							}
						});
					}
				});
			},
			// 清除图片
			clearImage() {
				this.tempImagePath = '';
				this.file_url = '';
			},
			// 消息列表中点击图片，全屏显示
			previewImg(url) {
				if (!url) return;
				uni.previewImage({
					urls: [url], // 需要预览的图片链接列表
					current: url, // 当前显示的图片链接
				});
			},
			// 定义联网搜索工具
			websearch() {
				this.web = this.web == 1 ? 0 : 1
			},
			deepthinks() {
				this.deepthink = this.deepthink == 1 ? 0 : 1
			},
			// 创建新对话
			createNewChat() {
				uni.showModal({
					title: '提示',
					content: '确定要开始新对话吗？',
					success: (res) => {
						if (res.confirm) {
							this.executeReset();
						}
					}
				});
			},
			// 执行真正的清空动作
			executeReset() {
				this.resetChatAction(); // 调用全局重置
				this.query = '';
				this.file_url = '';
				this.tempImagePath = '';
				uni.showToast({
					title: '已重置对话',
					icon: 'none'
				});
			},
			// 核心更改：sendMsg 逻辑精简
			async sendMsg() {
				if (!this.query && !this.file_url) return;

				const query = this.query;
				const file_url = this.file_url;
				const user_goal = uni.getStorageSync('user_diet_goal');

				// 1. 清空本地输入状态
				this.query = '';
				this.clearImage();

				// 2. 调用全局 Action 发送消息
				// 哪怕此时你切到了其他 Tab，这个 action 也会在后台继续跑
				await this.sendMsgAction({
					query,
					file_url,
					web: this.web,
					deepthink: this.deepthink,
					goal: user_goal
				});
			},
		}
	}
</script>

<style lang="scss" scoped>
	// 流式输出文本显示
	.streaming-text {
		white-space: pre-wrap;
		word-break: break-all;
		font-family: monospace;
		line-height: 1.6;
		font-size: 30rpx;
	}

	.popup-content {
		display: flex;
		flex-direction: column;
		background-color: #fff;
		padding: 20px;
		box-sizing: border-box;
	}

	.popup-height {
		width: 70vw;
		height: 100vh;
	}

	.popup-header {
		padding-bottom: 15px;
		border-bottom: 1px solid #eee;
		margin-bottom: 10px;

		.title {
			font-size: 18px;
			font-weight: bold;
			color: #333;
		}
	}

	.popup-scroll-view {
		flex: 1;
		overflow: hidden;
	}

	.history-item {
		padding: 12px 15px;
		margin-bottom: 8px;
		border-radius: 8px;
		border: 1px solid #f0f0f0;
		font-size: 14px;
		color: #444;

		&:active {
			background-color: #f9f9f9;
		}
	}

	.popup-footer {
		padding-top: 15px;
		border-top: 1px solid #eee;
		margin-top: 10px;
	}

	.empty-tip {
		text-align: center;
		color: #999;
		margin-top: 50px;
	}

	.websearch {
		background-color: royalblue !important;
	}

	/* 1. 全局容器：锁定全屏，禁止外部滚动 */
	.container {
		display: flex;
		flex-direction: column;
		height: 100vh;
		width: 100vw;
		background-color: #ffffff;
		position: fixed;
		top: 0;
		left: 0;
		overflow: hidden;
	}

	/* 2. 顶部固定栏 */
	.header {
		padding-top: var(--status-bar-height);
		height: calc(100rpx + var(--status-bar-height));
		flex-shrink: 0;
		display: flex;
		align-items: center;
		justify-content: space-between;
		padding: 0 30rpx;
		border-bottom: 1rpx solid #eee;
		background-color: #fff;
		z-index: 100;

		.title {
			font-size: 36rpx;
			font-weight: 600;
			color: #333;
		}

		.icon {
			width: 40rpx;
			height: 40rpx;
		}
	}

	/* 3. 中间内容区：独立滚动的 scroll-view */
	.chat-container {
		flex: 1;
		background-color: #f9f9f9;
		width: 100%;
		overflow: hidden;
	}

	.main {
		flex: 1;
		display: flex;
		flex-direction: column;
		align-items: center;
		justify-content: center;
		text-align: center;
		/* 增加一个内边距防止在大屏下太分散，在小屏下太局促 */
		padding-bottom: 100rpx;

		.logo-img {
			width: 320rpx;
			/* 稍微缩小一点，给文字腾空间 */
			height: auto;
			margin-bottom: 30rpx;
		}

		.hi {
			font-size: 40rpx;
			font-weight: bold;
			color: #333;
		}

		.desc {
			font-size: 28rpx;
			color: #666;
			margin-top: 24rpx;
			line-height: 48rpx;
			padding: 0 60rpx;

			.goal-tip {
				margin-top: 30rpx;
				font-size: 24rpx;
				color: #67c23a;
				/* 使用绿色系体现健康感 */
				background: rgba(103, 194, 58, 0.1);
				padding: 10rpx 20rpx;
				border-radius: 12rpx;
				display: inline-block;
				/* 保持居中缩放 */

				.tag {
					font-weight: bold;
					margin-right: 8rpx;
				}
			}
		}
	}

	.chat-item {
		display: flex;
		margin-bottom: 40rpx;
		padding: 0 30rpx;

		&.user {
			justify-content: flex-end;

			.user-msg {
				background-color: #c7d2fe;
				border-radius: 20rpx 20rpx 0 20rpx;
				padding: 20rpx;
				max-width: 80%;

				.img {
					margin-bottom: 15rpx;
					display: flex;
					justify-content: flex-end;

					image {
						max-width: 300rpx;
						max-height: 400rpx;
						border-radius: 12rpx;
						border: 1px solid rgba(0, 0, 0, 0.05);
					}
				}

				.msg-text {
					font-size: 30rpx;
					color: #333;
					word-break: break-all;
				}
			}
		}

		&.assistant {
			justify-content: flex-start;
			align-items: flex-start;

			.avatar {
				width: 60rpx;
				height: 60rpx;
				margin-right: 20rpx;
				border-radius: 50%;
			}

			.assistant-msg {
				background-color: #fff;
				border-radius: 20rpx 20rpx 20rpx 0;
				padding: 20rpx 30rpx;
				max-width: 75%;
				box-shadow: 0 4rpx 10rpx rgba(0, 0, 0, 0.05);
				font-size: 30rpx;
				line-height: 46rpx;
			}
		}
	}

	/* 4. 底部输入栏：适配 TabBar */
	.footer {
		flex-shrink: 0;
		background-color: #ffffff;
		border-top: 1rpx solid #eee;
		padding: 20rpx 20rpx;

		/* 核心：留出 TabBar 的空间，120rpx 是一般 TabBar 的高度 */
		padding-bottom: calc(120rpx + env(safe-area-inset-bottom));

		.upload-preview-wrapper {
			display: flex;
			margin-bottom: 15rpx;

			.preview-container {
				position: relative;
				width: 140rpx;
				height: 140rpx;

				image {
					width: 100%;
					height: 100%;
					border-radius: 16rpx;
					border: 1rpx solid #e5e7eb;
				}

				.delete-icon {
					position: absolute;
					top: -12rpx;
					right: -12rpx;
					width: 36rpx;
					height: 36rpx;
					background-color: #ef4444;
					color: white;
					border-radius: 50%;
					display: flex;
					align-items: center;
					justify-content: center;
				}
			}
		}

		.input {
			width: 100%;
			min-height: 70rpx;
			max-height: 240rpx;
			border-radius: 20rpx;
			background-color: #f6f6f6;
			padding: 15rpx 30rpx;
			font-size: 30rpx;
			margin-bottom: 20rpx;
			box-sizing: border-box;
		}

		.actions {
			display: flex;
			align-items: center;
			justify-content: space-between;

			.action-btn {
				display: flex;
				align-items: center;
				background-color: #f8f8f8;
				border-radius: 40rpx;
				padding: 10rpx 20rpx;
				font-size: 24rpx;

				.action-icon {
					width: 32rpx;
					height: 32rpx;
					margin-right: 8rpx;
				}
			}

			.send-btn {
				width: 70rpx;
				height: 70rpx;
				background-color: #c7d2fe;
				border-radius: 50%;
				display: flex;
				align-items: center;
				justify-content: center;

				.send-icon {
					width: 36rpx;
					height: 36rpx;
				}
			}
		}
	}

	.temp {
		height: 30rpx;
	}

	.temp1 {
		height: 60rpx;
		width: 100%;
	}
</style>