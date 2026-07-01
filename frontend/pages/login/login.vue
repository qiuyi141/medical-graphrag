<template>
	<view class="login-container">
		<view class="header">
			<text class="title">欢迎登录</text>
		</view>

		<view class="form-area">
			<view class="input-item">
				<input type="text" v-model="loginForm.account" placeholder="请输入账号" />
			</view>

			<view class="input-item">
				<input type="password" v-model="loginForm.password" placeholder="请输入密码" />
			</view>

			<button class="login-btn" @click="handleLogin">登录</button>

			<view class="action-links">
				<text @click="goToForget">忘记密码？</text>
				<text class="register" @click="goToRegister">立即注册</text>
			</view>
		</view>
	</view>
</template>

<script>
	import { BASE_URL } from '@/common/config.js';
	export default {
		data() {
			return {
				loginForm: {
					account: '',
					password: ''
				}
			};
		},
		methods: {
			handleLogin() {
				const {
					account,
					password
				} = this.loginForm;

				// 1. 非空校验
				if (!account.trim() || !password.trim()) {
					uni.showToast({
						title: '账号或密码不能为空',
						icon: 'none'
					});
					return;
				}

				// 2. 登录响应显示：正在旋转的“加载中”提示框
				uni.showLoading({
					title: '正在登录...'
				});

				// 3. 发起请求
				uni.request({
					url: BASE_URL +  '/user/login/',
					method: 'POST',
					data: {
						phone: account,
						password: password
					},
					success: (res) => {
						// 请求成功：关闭（隐藏）那个正在旋转的“加载中”提示框
						uni.hideLoading();

						if (res.data.code === 200) {
							// 1. 提取后端返回的新结构：token (加密水印) 和 userInfo (展示信息)
							const {
								token,
								userInfo,
								is_profile_completed,
								user_height,
								user_weight,
								user_diet_goal,
							} = res.data.data;
							// 确保身高和体重是否填充
							uni.setStorageSync('is_profile_completed', is_profile_completed)
							uni.setStorageSync('user_height', user_height)
							uni.setStorageSync('user_weight', user_weight)
							uni.setStorageSync('user_diet_goal', user_diet_goal)

							// 2. 保存 Token：这是后端的“公章”，不可伪造
							// 即使有人在 Storage 中改了这个字符串，后端校验签名也会失败
							uni.removeStorageSync('userToken');
							uni.setStorageSync('userToken', token);

							// 3. 保存 UserInfo：仅用于 UI 展示（如个人中心显示头像、昵称）
							// 为了安全，建议只存非敏感数据（如：username, avatar, phone）
							uni.setStorageSync('userInfo', userInfo);
							uni.switchTab({
							            url: '/pages/person/person' // 请确认你的实际路径
							        });
							
						} else {
							// 具体的错误提示
							uni.showToast({
								title: res.data.msg || '登录失败',
								icon: 'none'
							});
						}
					}
				});
			},
			// 忘记密码跳转
			goToForget() {
				uni.navigateTo({
					url: '/pages/login/forget'
				});
			},
			// 注册用户跳转
			goToRegister() {
				uni.navigateTo({
					url: '/pages/login/register'
				});
			}
		}
	};
</script>

<style lang="scss">
	.login-container {
		padding: 60rpx;

		.header {
			margin-top: 100rpx;
			margin-bottom: 80rpx;

			.title {
				font-size: 48rpx;
				font-weight: bold;
				color: #333;
			}
		}

		.input-item {
			border-bottom: 1px solid #eee;
			margin-bottom: 40rpx;
			padding: 20rpx 0;

			input {
				width: 100%;
				font-size: 30rpx;
			}
		}

		.login-btn {
			background-color: #007aff;
			color: white;
			border-radius: 50rpx;
			margin-top: 60rpx;
		}

		.action-links {
			display: flex;
			justify-content: space-between;
			margin-top: 30rpx;
			font-size: 26rpx;
			color: #666;

			.register {
				color: #007aff;
			}
		}
	}
</style>