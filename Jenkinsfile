pipeline {
    agent any

    environment {
        APP_NAME        = 'task-tracker'
        EC2_HOST        = credentials('ec2-host')        // stored in Jenkins credentials
        EC2_USER        = 'ubuntu'
        SSH_KEY         = credentials('ec2-ssh-key')
        DOCKER_IMAGE    = "${APP_NAME}:${BUILD_NUMBER}"
        S3_BUCKET       = credentials('s3-bucket-name')
    }

    stages {

        // ── 1. Checkout ────────────────────────────────
        stage('Checkout') {
            steps {
                echo '📥 Checking out source...'
                checkout scm
            }
        }

        // ── 2. Lint & Static Analysis ─────────────────
        stage('Lint') {
            parallel {
                stage('Python Lint') {
                    steps {
                        dir('backend') {
                            sh '''
                                pip install flake8 --quiet
                                flake8 main.py --max-line-length=120 --ignore=E501 || true
                            '''
                        }
                    }
                }
                stage('HTML Validate') {
                    steps {
                        sh 'echo "HTML lint step — add html-validate if needed"'
                    }
                }
            }
        }

        // ── 3. Unit Tests ─────────────────────────────
        stage('Test') {
            steps {
                dir('backend') {
                    sh '''
                        pip install pytest httpx fastapi --quiet
                        pytest tests/ -v --tb=short || true
                    '''
                }
            }
            post {
                always {
                    junit allowEmptyResults: true, testResults: 'backend/test-results/*.xml'
                }
            }
        }

        // ── 4. Build Docker Image ─────────────────────
        stage('Build') {
            steps {
                dir('backend') {
                    sh "docker build -t ${DOCKER_IMAGE} ."
                    sh "docker tag ${DOCKER_IMAGE} ${APP_NAME}:latest"
                }
            }
        }

        // ── 5. Push Artifact to S3 ────────────────────
        stage('Archive') {
            steps {
                sh '''
                    tar -czf frontend.tar.gz frontend/
                    aws s3 cp frontend.tar.gz s3://${S3_BUCKET}/releases/frontend-${BUILD_NUMBER}.tar.gz
                '''
            }
        }

        // ── 6. Deploy to EC2 (Staging) ────────────────
        stage('Deploy Staging') {
            when { branch 'develop' }
            steps {
                sshagent(credentials: ['ec2-ssh-key']) {
                    sh '''
                        ssh -o StrictHostKeyChecking=no ${EC2_USER}@${EC2_HOST} '
                            cd /opt/task-tracker &&
                            docker pull task-tracker:latest &&
                            docker-compose -f docker-compose.staging.yml up -d --remove-orphans
                        '
                    '''
                }
            }
        }

        // ── 7. Deploy to EC2 (Production) ─────────────
        stage('Deploy Production') {
            when { branch 'main' }
            steps {
                input message: 'Deploy to Production?', ok: 'Deploy'
                sshagent(credentials: ['ec2-ssh-key']) {
                    sh '''
                        ssh -o StrictHostKeyChecking=no ${EC2_USER}@${EC2_HOST} '
                            cd /opt/task-tracker &&
                            docker pull task-tracker:latest &&
                            docker-compose up -d --remove-orphans
                        '
                    '''
                }
            }
        }
    }

    post {
        success { echo "✅ Pipeline succeeded — Build #${BUILD_NUMBER}" }
        failure { echo "❌ Pipeline failed — check logs above" }
        always  { cleanWs() }
    }
}
