#include <stdio.h>

void split(int total, int *m, int *s) {
    *m = total / 60;
    *s = total - 60;
}

int main(void) {
    int total, m, s;
    scanf("%d", &total);
    split(total, &m, &s);
    printf("%d %d\n", m, s);
    return 0;
}
